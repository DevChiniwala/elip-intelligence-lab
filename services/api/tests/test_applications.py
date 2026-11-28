import pytest

from app import applications, matching, memory
from app.db import uid
from app.errors import DomainError
from app.schemas import ApplicationInput, FeedbackInput, PreferenceInput, PreviewInput, TransitionInput


def create(db, user_id, job="syn-030"):
    return applications.create(db, user_id, ApplicationInput(job_id=job))


def move(db, user_id, app, status, **kwargs):
    return applications.transition(
        db,
        user_id,
        app["id"],
        TransitionInput(new_status=status, expected_version=app["version"], idempotency_key=uid(), **kwargs),
    )


def test_duplicate_application_prevented(db, user_id):
    create(db, user_id)
    with pytest.raises(DomainError) as exc:
        create(db, user_id)
    assert exc.value.code == "duplicate_application"


def test_valid_stages_and_atomic_events(db, user_id):
    app = create(db, user_id)
    for status in ["preparing", "applied", "interviewing", "offer", "accepted"]:
        app = move(db, user_id, app, status)
    detail = applications.detail(db, user_id, app["id"])
    assert app["version"] == 6 and len(detail["events"]) == 6
    assert detail["events"][0]["new_status"] == "accepted"


@pytest.mark.parametrize("target", ["interviewing", "offer", "accepted"])
def test_invalid_stages(db, user_id, target):
    app = create(db, user_id)
    with pytest.raises(DomainError) as exc:
        move(db, user_id, app, target)
    assert exc.value.code == "invalid_transition"
    assert applications.detail(db, user_id, app["id"])["version"] == 1


def test_idempotent_status_events(db, user_id):
    app = create(db, user_id)
    request = TransitionInput(new_status="applied", expected_version=1, idempotency_key=uid())
    applications.transition(db, user_id, app["id"], request)
    replayed = applications.transition(db, user_id, app["id"], request)
    assert replayed["replayed"] is True and replayed["version"] == 2
    assert len(applications.detail(db, user_id, app["id"])["events"]) == 2
    with pytest.raises(DomainError):
        applications.transition(
            db, user_id, app["id"], request.model_copy(update={"new_status": "interviewing"})
        )


def test_correction_reopening_and_duplicate(db, user_id):
    app = move(db, user_id, create(db, user_id), "rejected")
    with pytest.raises(DomainError):
        move(db, user_id, app, "saved", correction=True)
    app = move(db, user_id, app, "saved", correction=True, reason="Accidental rejection; explicit undo")
    assert app["event"]["event_type"] == "correction"
    with pytest.raises(DomainError):
        move(db, user_id, app, "saved")


def test_candidate_versus_employer_rejection(db, user_id):
    for job in ["syn-001", "syn-031", "syn-061"]:
        app = create(db, user_id, job)
        applications.feedback(
            db, user_id, FeedbackInput(application_id=app["id"], actor="employer", reason="too_much_frontend")
        )
    assert not applications.suggestions(db, user_id)
    assert not memory.active(db, user_id)


def build_suggestion(db, user_id):
    for job in ["syn-001", "syn-031", "syn-061"]:
        app = create(db, user_id, job)
        move(db, user_id, app, "rejected", actor="candidate", reason="too_much_frontend")
    return applications.suggestions(db, user_id)[0]


def test_suggestion_confirmation_reuses_preview(db, user_id):
    suggestion = build_suggestion(db, user_id)
    assert len(suggestion["evidence"]) == 3 and not memory.active(db, user_id)
    preview = matching.preview(
        db,
        user_id,
        PreviewInput(
            changes=[PreferenceInput.model_validate(suggestion["proposal"])],
            expected_revision=0,
            suggestion_id=suggestion["id"],
        ),
    )
    assert preview["summary"]["reranked"] > 0
    matching.commit(db, user_id, preview["id"])
    assert memory.active(db, user_id)[0]["constraint_type"] == "soft"
    assert applications.suggestions(db, user_id)[0]["status"] == "confirmed"


def test_suggestion_dismissal(client, db, user_id):
    suggestion = build_suggestion(db, user_id)
    db.commit()
    response = client.post(
        f"/api/v1/feedback/suggestions/{suggestion['id']}/dismiss", json={"do_not_suggest": True}
    )
    assert response.status_code == 200 and response.json()["status"] == "suppressed"
    assert not memory.active(db, user_id)
    assert client.post(f"/api/v1/feedback/suggestions/{suggestion['id']}/dismiss", json={}).status_code == 409


def test_one_signal_and_duplicate_never_promoted(db, user_id):
    app = create(db, user_id, "syn-001")
    body = FeedbackInput(
        application_id=app["id"], actor="candidate", reason="too_much_frontend", durable=True
    )
    applications.feedback(db, user_id, body)
    assert applications.feedback(db, user_id, body)["duplicate"]
    assert not applications.suggestions(db, user_id) and not memory.active(db, user_id)


def test_ignore_requires_new_evidence_but_suppression_is_permanent(client, db, user_id):
    suggestion = build_suggestion(db, user_id)
    db.commit()
    assert (
        client.post(
            f"/api/v1/feedback/suggestions/{suggestion['id']}/dismiss", json={"do_not_suggest": False}
        ).status_code
        == 200
    )
    for job in ["syn-091", "syn-121", "syn-151"]:
        app = create(db, user_id, job)
        move(db, user_id, app, "rejected", actor="candidate", reason="too_much_frontend")
    pending = [s for s in applications.suggestions(db, user_id) if s["status"] == "pending"]
    assert len(pending) == 1 and len(pending[0]["evidence"]) == 3
    assert not set(e["id"] for e in pending[0]["evidence"]) & set(e["id"] for e in suggestion["evidence"])
    db.commit()
    assert (
        client.post(
            f"/api/v1/feedback/suggestions/{pending[0]['id']}/dismiss", json={"do_not_suggest": True}
        ).status_code
        == 200
    )
    for job in ["syn-181", "syn-211", "syn-231"]:
        app = create(db, user_id, job)
        move(db, user_id, app, "rejected", actor="candidate", reason="too_much_frontend")
    assert not [s for s in applications.suggestions(db, user_id) if s["status"] == "pending"]


def test_application_api_notes_archive_current_assessment(client):
    response = client.post("/api/v1/applications", json={"job_id": "syn-030"})
    assert response.status_code == 200, response.text
    app_id = response.json()["id"]
    updated = client.patch(
        f"/api/v1/applications/{app_id}",
        json={
            "expected_version": 1,
            "note": "Round one: evaluation design",
            "note_kind": "interview",
            "follow_up": "2026-12-01",
            "deadline": "2026-12-10",
            "resume_version": "v2.pdf",
            "archived": True,
        },
    )
    assert updated.status_code == 200, updated.text
    detail = client.get(f"/api/v1/applications/{app_id}").json()
    assert detail["notes"][0]["kind"] == "interview" and detail["archived"]
    assert len(client.get(f"/api/v1/applications/{app_id}/events").json()["events"]) == 2
    assert (
        client.patch(
            f"/api/v1/applications/{app_id}", json={"expected_version": 1, "note": "stale"}
        ).status_code
        == 409
    )
    assert len(client.get("/api/v1/applications").json()["applications"]) == 1


def test_manual_opportunity(client):
    assert client.post("/api/v1/applications", json={"title": "", "company": ""}).status_code == 422
    app = client.post(
        "/api/v1/applications",
        json={
            "title": "Manual research role",
            "company": "Synthetic Example",
            "description": "User-provided fixture",
        },
    ).json()
    detail = client.get(f"/api/v1/applications/{app['id']}").json()
    assert detail["job"]["manual"] and "not normalized" in detail["current_assessment"]["message"]


def test_application_transaction_rollback(db, user_id):
    app = create(db, user_id)
    db.commit()
    move(db, user_id, app, "applied")
    db.rollback()
    detail = applications.detail(db, user_id, app["id"])
    assert detail["status"] == "saved" and len(detail["events"]) == 1


def test_zero_data_analytics(client):
    data = client.get("/api/v1/insights").json()
    assert data["total_applications"] == 0
    assert data["interview_conversion"] is None and data["average_response_days"] is None


def test_confirm_and_feedback_endpoints(client, db, user_id):
    suggestion = build_suggestion(db, user_id)
    db.commit()
    assert client.get("/api/v1/feedback/suggestions").json()["suggestions"]
    preview = client.post(
        "/api/v1/matches/preview",
        json={"changes": [suggestion["proposal"]], "expected_revision": 0, "suggestion_id": suggestion["id"]},
    ).json()
    confirmed = client.post(
        f"/api/v1/feedback/suggestions/{suggestion['id']}/confirm", json={"preview_id": preview["id"]}
    )
    assert confirmed.status_code == 200, confirmed.text
    app = client.post("/api/v1/applications", json={"job_id": "syn-090"}).json()
    assert (
        client.post(
            "/api/v1/feedback",
            json={"application_id": app["id"], "actor": "temporary", "reason": "job_expired"},
        ).status_code
        == 200
    )
