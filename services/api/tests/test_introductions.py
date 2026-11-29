from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import func, select

from app import applications, introductions, memory
from app.config import settings
from app.db import now, uid
from app.errors import DomainError
from app.models import (
    Application,
    FeedbackEvent,
    InterviewMeeting,
    IntroductionEvent,
    IntroductionRequest,
    NotificationDelivery,
)
from app.schemas import ApplicationInput, FollowUpInput, MeetingInput, TransitionInput
from app.seed import seed


def setup_app(db, user_id, status="completed"):
    app = applications.create(db, user_id, ApplicationInput(job_id="syn-030"))
    app = applications.transition(
        db,
        user_id,
        app["id"],
        TransitionInput(new_status="applied", expected_version=1, idempotency_key=uid()),
    )
    meeting = introductions.record_meeting(
        db,
        user_id,
        app["id"],
        MeetingInput(
            starts_at=(now() - timedelta(days=1)).replace(tzinfo=UTC),
            status=status,
            expected_application_version=app["version"],
            idempotency_key=uid(),
        ),
    )
    db.commit()
    return app["id"], meeting


def request_body(db, app_id, meeting, **extra):
    return {
        "previous_meeting_id": meeting["id"],
        "proposed_start_at": (now() + timedelta(days=2)).replace(tzinfo=UTC).isoformat(),
        "expected_application_version": db.get(Application, app_id).version,
        "idempotency_key": uid(),
        **extra,
    }


def create(client, db, app_id, meeting, **extra):
    response = client.post(
        f"/api/v1/applications/{app_id}/follow-up-requests", json=request_body(db, app_id, meeting, **extra)
    )
    assert response.status_code == 200, response.text
    return response.json()


def deliver(client, row, outcome="success", **extra):
    return client.post(
        f"/api/v1/demo/follow-up-requests/{row['id']}/delivery",
        json={
            "expected_version": row["delivery"]["version"],
            "outcome": outcome,
            "idempotency_key": uid(),
            **extra,
        },
    )


def test_after_exactly_one_interview_persisted_request_and_separate_delivery(client, db, user_id):
    app_id, meeting = setup_app(db, user_id)
    state = client.get(f"/api/v1/applications/{app_id}/follow-ups").json()
    assert len(state["meetings"]) == 1 and state["eligibility"]["eligible"]
    revision = memory.revision(db, user_id)
    row = create(client, db, app_id, meeting)
    assert row["status"] == "pending" and row["delivery"]["status"] == "queued"
    assert not client.get("/api/v1/demo/follow-up-inbox").json()["requests"]
    assert (
        client.post(
            f"/api/v1/demo/follow-up-requests/{row['id']}/respond",
            json={"decision": "accepted", "expected_version": 1, "idempotency_key": uid()},
        ).status_code
        == 409
    )
    assert deliver(client, row).json()["delivery"]["status"] == "delivered"
    assert len(client.get("/api/v1/demo/follow-up-inbox").json()["requests"]) == 1
    assert memory.revision(db, user_id) == revision


def test_elapsed_time_requires_explicit_outcome_and_no_show_is_not_dislike(client, db, user_id):
    app_id, meeting = setup_app(db, user_id, "scheduled")
    state = client.get(f"/api/v1/applications/{app_id}/follow-ups").json()
    assert state["eligibility"]["code"] == "outcome_unconfirmed"
    assert state["meetings"][0]["status"] == "scheduled"
    assert (
        client.post(
            f"/api/v1/applications/{app_id}/follow-up-requests", json=request_body(db, app_id, meeting)
        ).json()["error"]["code"]
        == "outcome_unconfirmed"
    )
    result = client.patch(
        f"/api/v1/applications/{app_id}/meetings/{meeting['id']}",
        json={"status": "no_show", "expected_version": 1, "idempotency_key": uid()},
    )
    assert result.status_code == 200
    assert create(client, db, app_id, meeting)["status"] == "pending"
    assert not db.scalar(select(FeedbackEvent).where(FeedbackEvent.user_id == user_id))


def test_three_uncertain_responses_reconcile_same_operation(client, db, user_id):
    app_id, meeting = setup_app(db, user_id)
    body = request_body(db, app_id, meeting)
    ids = []
    for _ in range(3):
        response = client.post(f"/api/v1/applications/{app_id}/follow-up-requests", json=body)
        assert response.status_code == 200
        ids.append(response.json()["id"])
    assert len(set(ids)) == 1
    found = client.get(f"/api/v1/applications/{app_id}/follow-up-requests/by-key/{body['idempotency_key']}")
    assert found.json()["id"] == ids[0]
    assert (
        db.scalar(select(func.count(IntroductionRequest.id)).where(IntroductionRequest.user_id == user_id))
        == 1
    )
    assert (
        db.scalar(select(func.count(NotificationDelivery.id)).where(NotificationDelivery.user_id == user_id))
        == 1
    )
    altered = {**body, "message": "A different logical request"}
    assert (
        client.post(f"/api/v1/applications/{app_id}/follow-up-requests", json=altered).json()["error"]["code"]
        == "idempotency_conflict"
    )
    assert client.get(f"/api/v1/applications/{app_id}/follow-up-requests/by-key/{uid()}").status_code == 404


def test_different_key_does_not_duplicate_pending_request(client, db, user_id):
    app_id, meeting = setup_app(db, user_id)
    row = create(client, db, app_id, meeting)
    error = client.post(
        f"/api/v1/applications/{app_id}/follow-up-requests", json=request_body(db, app_id, meeting)
    )
    assert error.status_code == 409 and error.json()["error"]["details"]["request_id"] == row["id"]


def test_delivery_failure_retry_and_idempotency(client, db, user_id):
    app_id, meeting = setup_app(db, user_id)
    row = create(client, db, app_id, meeting)
    key = uid()
    failed = deliver(client, row, "temporary_failure", idempotency_key=key).json()
    replayed = deliver(client, row, "temporary_failure", idempotency_key=key).json()
    assert failed["id"] == replayed["id"] and replayed["delivery"]["attempts"] == 1
    assert failed["status"] == "pending" and failed["delivery"]["status"] == "failed"
    assert not client.get("/api/v1/demo/follow-up-inbox").json()["requests"]
    success = deliver(client, failed).json()
    assert success["id"] == row["id"] and success["delivery"]["attempts"] == 2
    assert success["delivery"]["delivered_at"].endswith("Z")
    assert deliver(client, success).status_code == 409
    assert (
        db.scalar(select(func.count(IntroductionRequest.id)).where(IntroductionRequest.user_id == user_id))
        == 1
    )


def test_acceptance_idempotent_creates_new_meeting_and_preserves_first(client, db, user_id):
    app_id, first = setup_app(db, user_id)
    row = create(client, db, app_id, first)
    deliver(client, row)
    body = {"decision": "accepted", "expected_version": 1, "idempotency_key": uid()}
    accepted = client.post(f"/api/v1/demo/follow-up-requests/{row['id']}/respond", json=body).json()
    again = client.post(f"/api/v1/demo/follow-up-requests/{row['id']}/respond", json=body).json()
    assert accepted["accepted_meeting_id"] == again["accepted_meeting_id"] != first["id"]
    assert db.get(InterviewMeeting, first["id"]).status == "completed"
    history = client.get(f"/api/v1/applications/{app_id}/follow-ups").json()
    assert len(history["meetings"]) == 2 and history["eligibility"]["code"] == "meeting_upcoming"
    new_meeting = db.get(InterviewMeeting, accepted["accepted_meeting_id"])
    assert new_meeting.previous_meeting_id == first["id"]
    assert db.get(Application, app_id).status == "applied"
    assert not db.scalar(select(FeedbackEvent).where(FeedbackEvent.user_id == user_id))


def test_subsequent_round_does_not_hit_lifetime_unique_constraint(client, db, user_id):
    app_id, first = setup_app(db, user_id)
    row = create(client, db, app_id, first)
    deliver(client, row)
    accepted = client.post(
        f"/api/v1/demo/follow-up-requests/{row['id']}/respond",
        json={"decision": "accepted", "expected_version": 1, "idempotency_key": uid()},
    ).json()
    next_meeting = db.get(InterviewMeeting, accepted["accepted_meeting_id"])
    next_meeting.starts_at, next_meeting.ends_at = now() - timedelta(hours=2), now() - timedelta(hours=1)
    db.commit()
    outcome = client.patch(
        f"/api/v1/applications/{app_id}/meetings/{next_meeting.id}",
        json={"status": "completed", "expected_version": 1, "idempotency_key": uid()},
    )
    assert outcome.status_code == 200
    second = create(client, db, app_id, outcome.json())
    assert second["id"] != row["id"]
    assert (
        db.scalar(select(func.count(IntroductionRequest.id)).where(IntroductionRequest.user_id == user_id))
        == 2
    )


@pytest.mark.parametrize("decision", ["declined", "cancelled"])
def test_terminal_request_allows_new_request_without_memory_feedback(client, db, user_id, decision):
    app_id, meeting = setup_app(db, user_id)
    row = create(client, db, app_id, meeting)
    if decision == "declined":
        deliver(client, row)
        endpoint, payload = (
            f"/api/v1/demo/follow-up-requests/{row['id']}/respond",
            {"decision": "declined", "reason": "Synthetic scheduling conflict"},
        )
    else:
        endpoint, payload = f"/api/v1/follow-up-requests/{row['id']}/cancel", {}
    body = {"expected_version": 1, "idempotency_key": uid(), **payload}
    assert client.post(endpoint, json=body).status_code == 200
    assert client.post(endpoint, json=body).json()["replayed"]
    assert create(client, db, app_id, meeting)["id"] != row["id"]
    assert memory.revision(db, user_id) == 0 and not db.scalar(
        select(FeedbackEvent).where(FeedbackEvent.user_id == user_id)
    )


def test_stale_versions_and_future_outcome_fail_actionably(client, db, user_id):
    app_id, first = setup_app(db, user_id, "scheduled")
    body = {"status": "completed", "expected_version": 20, "idempotency_key": uid()}
    assert (
        client.patch(f"/api/v1/applications/{app_id}/meetings/{first['id']}", json=body).json()["error"][
            "code"
        ]
        == "meeting_conflict"
    )
    body["expected_version"] = 1
    assert client.patch(f"/api/v1/applications/{app_id}/meetings/{first['id']}", json=body).status_code == 200
    stale = request_body(db, app_id, first, expected_application_version=1)
    assert client.post(f"/api/v1/applications/{app_id}/follow-up-requests", json=stale).json()["error"][
        "retryable"
    ]
    row = create(client, db, app_id, first)
    deliver(client, row)
    result = client.post(
        f"/api/v1/demo/follow-up-requests/{row['id']}/respond",
        json={"decision": "declined", "expected_version": 99, "idempotency_key": uid()},
    )
    assert result.status_code == 409


@pytest.mark.parametrize("bad", ["past", "naive", "duration", "too_long"])
def test_input_validation(client, db, user_id, bad):
    app_id, meeting = setup_app(db, user_id)
    value = {
        "past": {"proposed_start_at": "2000-01-01T00:00:00Z"},
        "naive": {"proposed_start_at": "2035-01-01T00:00:00"},
        "duration": {"duration_minutes": 17},
        "too_long": {"message": "x" * 1001},
    }[bad]
    assert (
        client.post(
            f"/api/v1/applications/{app_id}/follow-up-requests",
            json=request_body(db, app_id, meeting, **value),
        ).status_code
        == 422
    )


def test_timezone_offsets_normalized_to_utc(client, db, user_id):
    app_id, meeting = setup_app(db, user_id)
    value = datetime.now(UTC) + timedelta(days=7)
    offset = value.astimezone(__import__("datetime").timezone(timedelta(hours=5, minutes=30)))
    row = create(client, db, app_id, meeting, proposed_start_at=offset.isoformat())
    assert datetime.fromisoformat(row["proposed_start_at"]) == value


@pytest.mark.parametrize("closed", ["rejected", "withdrawn", "accepted", "archived"])
def test_inactive_application_prevents_outreach(client, db, user_id, closed):
    app_id, meeting = setup_app(db, user_id)
    app = db.get(Application, app_id)
    if closed == "archived":
        app.archived = True
    else:
        app.status = closed
    db.commit()
    error = client.post(
        f"/api/v1/applications/{app_id}/follow-up-requests", json=request_body(db, app_id, meeting)
    )
    assert error.json()["error"]["code"] == "application_inactive"


def test_no_notification_or_history_when_transaction_rolls_back(client, db, user_id, monkeypatch):
    app_id, meeting = setup_app(db, user_id)
    version = db.get(Application, app_id).version

    def fail(*args, **kwargs):
        raise DomainError(503, "synthetic_storage_failure", "Synthetic storage failure")

    monkeypatch.setattr(introductions, "append_event", fail)
    result = client.post(
        f"/api/v1/applications/{app_id}/follow-up-requests", json=request_body(db, app_id, meeting)
    )
    assert result.status_code == 503
    assert db.get(Application, app_id).version == version
    assert not db.scalar(select(IntroductionRequest).where(IntroductionRequest.user_id == user_id))
    assert not db.scalar(select(NotificationDelivery).where(NotificationDelivery.user_id == user_id))


def test_tenant_isolation_and_manual_scope(client, db, user_id):
    other = "other-" + uid()
    seed(db, other)
    other_app, meeting = setup_app(db, other)
    request = introductions.create(
        db, other, other_app, FollowUpInput.model_validate(request_body(db, other_app, meeting))
    )
    db.commit()
    for url in [
        f"/api/v1/applications/{other_app}/follow-ups",
        f"/api/v1/follow-up-requests/{request['id']}",
    ]:
        assert client.get(url).status_code == 404
    assert (
        client.post(
            f"/api/v1/demo/follow-up-requests/{request['id']}/delivery",
            json={"expected_version": 1, "idempotency_key": uid()},
        ).status_code
        == 404
    )
    assert not client.get("/api/v1/demo/follow-up-inbox").json()["requests"]
    manual = applications.create(db, user_id, ApplicationInput(title="Manual job", company="Manual company"))
    db.commit()
    assert (
        client.get(f"/api/v1/applications/{manual['id']}/follow-ups").json()["eligibility"]["code"]
        == "simulation_only"
    )


def test_export_and_cascading_deletion(client, db, user_id):
    app_id, meeting = setup_app(db, user_id)
    create(client, db, app_id, meeting, message="SyntheticFollowUpPrivacyMarker")
    data = client.get("/api/v1/data/export").json()["introductions"]
    assert len(data["meetings"]) == len(data["requests"]) == 1 and data["events"]
    assert client.request("DELETE", "/api/v1/data", json={"expected_revision": 0}).status_code == 200
    for model in [InterviewMeeting, IntroductionRequest, IntroductionEvent, NotificationDelivery]:
        assert not db.scalar(select(model).where(model.user_id == user_id))


def test_concurrent_requests_create_one_pending_record(factory, db, user_id):
    app_id, meeting = setup_app(db, user_id)
    body = request_body(db, app_id, meeting)

    def submit(_):
        try:
            with factory.begin() as session:
                return introductions.create(
                    session, user_id, app_id, FollowUpInput.model_validate({**body, "idempotency_key": uid()})
                )["id"]
        except DomainError as exc:
            return exc.code

    with ThreadPoolExecutor(max_workers=2) as executor:
        results = list(executor.map(submit, range(2)))
    assert sum(result in {"pending_request_exists", "application_conflict"} for result in results) == 1
    db.expire_all()
    assert (
        db.scalar(
            select(func.count(IntroductionRequest.id)).where(IntroductionRequest.application_id == app_id)
        )
        == 1
    )


def test_demo_disabled_does_not_simulate_employer_actions(client, db, user_id, monkeypatch):
    app_id, meeting = setup_app(db, user_id)
    monkeypatch.setattr(settings(), "demo_mode", False)
    assert client.get("/api/v1/demo/follow-up-inbox").status_code == 403
    assert (
        client.post(
            f"/api/v1/applications/{app_id}/follow-up-requests", json=request_body(db, app_id, meeting)
        ).status_code
        == 403
    )


def test_acceptance_failure_rolls_back_request_meeting_and_app_version(client, db, user_id, monkeypatch):
    app_id, meeting = setup_app(db, user_id)
    row = create(client, db, app_id, meeting)
    deliver(client, row)
    version = db.get(Application, app_id).version

    def fail(*args, **kwargs):
        raise DomainError(503, "fixture_failure", "Synthetic event storage failure")

    monkeypatch.setattr(introductions, "append_event", fail)
    response = client.post(
        f"/api/v1/demo/follow-up-requests/{row['id']}/respond",
        json={"decision": "accepted", "expected_version": 1, "idempotency_key": uid()},
    )
    assert response.status_code == 503
    assert db.get(IntroductionRequest, row["id"]).status == "pending"
    assert db.get(Application, app_id).version == version
    assert (
        db.scalar(select(func.count(InterviewMeeting.id)).where(InterviewMeeting.application_id == app_id))
        == 1
    )


def test_elapsed_proposal_cannot_create_a_backdated_follow_up(client, db, user_id):
    app_id, meeting = setup_app(db, user_id)
    row = create(client, db, app_id, meeting)
    deliver(client, row)
    db.get(IntroductionRequest, row["id"]).proposed_start_at = now() - timedelta(hours=1)
    db.commit()
    response = client.post(
        f"/api/v1/demo/follow-up-requests/{row['id']}/respond",
        json={"decision": "accepted", "expected_version": 1, "idempotency_key": uid()},
    )
    assert response.status_code == 422 and response.json()["error"]["code"] == "proposed_time_elapsed"
    assert db.get(IntroductionRequest, row["id"]).status == "pending"


def test_future_meeting_must_not_be_marked_completed(client, db, user_id):
    app_id, _ = setup_app(db, user_id)
    result = client.post(
        f"/api/v1/applications/{app_id}/meetings",
        json={
            "starts_at": (now() + timedelta(days=1)).replace(tzinfo=UTC).isoformat(),
            "status": "completed",
            "expected_application_version": db.get(Application, app_id).version,
            "idempotency_key": uid(),
        },
    )
    assert result.status_code == 422


def test_stale_previous_meeting_and_request_history_pagination(client, db, user_id):
    app_id, first = setup_app(db, user_id)
    newer = introductions.record_meeting(
        db,
        user_id,
        app_id,
        MeetingInput(
            starts_at=(now() - timedelta(hours=2)).replace(tzinfo=UTC),
            status="completed",
            expected_application_version=db.get(Application, app_id).version,
            idempotency_key=uid(),
        ),
    )
    db.commit()
    assert (
        client.post(
            f"/api/v1/applications/{app_id}/follow-up-requests", json=request_body(db, app_id, first)
        ).json()["error"]["code"]
        == "stale_meeting"
    )
    for _ in range(3):
        row = create(client, db, app_id, newer)
        assert (
            client.post(
                f"/api/v1/follow-up-requests/{row['id']}/cancel",
                json={"expected_version": 1, "idempotency_key": uid()},
            ).status_code
            == 200
        )
    first_page = client.get(f"/api/v1/applications/{app_id}/follow-ups?limit=2").json()
    second = client.get(
        f"/api/v1/applications/{app_id}/follow-ups?limit=2&before={first_page['next_cursor']}"
    ).json()
    assert len(first_page["requests"]) == 2 and len(second["requests"]) == 1
    assert len({r["id"] for page in [first_page, second] for r in page["requests"]}) == 3
