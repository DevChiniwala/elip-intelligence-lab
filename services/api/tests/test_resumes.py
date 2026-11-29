from copy import deepcopy

from app import resumes
from app.db import uid
from app.models import ResumeReview
from app.seed import seed


def create(client, job_id="syn-001"):
    result = client.post("/api/v1/resume/reviews", json={"job_id": job_id})
    assert result.status_code == 200, result.text
    return result.json()


def decide(client, review, change_id, decision="apply"):
    return client.patch(
        f"/api/v1/resume/reviews/{review['id']}/decision",
        json={
            "change_id": change_id,
            "decision": decision,
            "expected_version": review["version"],
        },
    )


def test_review_decisions_persist_and_export_only_reviewed_source(client):
    review = create(client)
    assert review["missing_skills"] == ["react", "typescript"]
    assert all(c["guard"]["passed"] for c in review["changes"])
    assert not review["export_ready"]
    assert client.get(f"/api/v1/resume/reviews/{review['id']}/export").status_code == 409
    for change in review["changes"]:
        review = decide(client, review, change["id"], "keep" if change["id"] == "summary" else "apply").json()
    restored = client.get(f"/api/v1/resume/reviews/{review['id']}").json()
    assert restored["reviewed"] == 3 and restored["export_ready"]
    exported = client.get(f"/api/v1/resume/reviews/{review['id']}/export").json()
    assert exported["filename"] == "reviewed-synthetic-resume.md"
    assert "Target role:" not in exported["content"]
    assert "35 ms retrieval latency reduction" in exported["content"]
    assert "offline synthetic benchmark" in exported["content"]
    skills = next(c for c in restored["changes"] if c["id"] == "skills")["suggested"]
    assert "react" not in skills and "typescript" not in skills
    assert client.get("/api/v1/resume/reviews").json()["reviews"][0]["reviewed"] == 3


def test_concurrent_decision_rejected_without_lost_update(client):
    review = create(client)
    assert decide(client, review, "summary").status_code == 200
    stale = decide(client, review, "skills", "keep")
    assert stale.status_code == 409 and stale.json()["error"]["code"] == "review_conflict"
    detail = client.get(f"/api/v1/resume/reviews/{review['id']}").json()
    assert detail["version"] == 2 and detail["reviewed"] == 1


def test_scope_broadening_blocked_on_apply_and_export(client, db):
    review = create(client)
    row = db.get(ResumeReview, review["id"])
    data = deepcopy(row.data)
    data["changes"][2]["suggested_claims"][0]["metric"] = "pipeline latency reduction"
    row.data = data
    db.commit()
    blocked = decide(client, review, "benchmark")
    assert blocked.status_code == 409 and blocked.json()["error"]["code"] == "unsupported_claim"
    review = decide(client, review, "benchmark", "keep").json()
    for change_id in ["summary", "skills"]:
        review = decide(client, review, change_id).json()
    assert client.get(f"/api/v1/resume/reviews/{review['id']}/export").status_code == 200
    row = db.get(ResumeReview, review["id"])
    data = deepcopy(row.data)
    data["changes"][2]["decision"] = "apply"
    row.data = data
    db.commit()
    assert client.get(f"/api/v1/resume/reviews/{review['id']}/export").status_code == 409


def test_resume_tenant_isolation_and_export(client, db):
    other = "other-" + uid()
    seed(db, other)
    review = resumes.create(db, other, "syn-030")
    db.commit()
    for suffix in ["", "/export"]:
        assert client.get(f"/api/v1/resume/reviews/{review['id']}{suffix}").status_code == 404
    assert decide(client, review, "summary").status_code == 404
    assert client.get("/api/v1/resume/reviews").json()["reviews"] == []
    mine = create(client)
    exported = client.get("/api/v1/data/export").json()
    assert [r["id"] for r in exported["resume_reviews"]] == [mine["id"]]


def test_resume_guards_validation_and_privacy(client, db, user_id):
    from app import memory
    from tests.test_memory import location

    assert client.post("/api/v1/resume/reviews", json={"job_id": "missing"}).status_code == 404
    review = create(client)
    row = db.get(ResumeReview, review["id"])
    data = deepcopy(row.data)
    data["changes"][0]["suggested"] = "An unsupported new employment claim"
    data["changes"][1]["suggested"] += ", invented skill"
    row.data = data
    db.commit()
    assert decide(client, review, "summary").status_code == 409
    assert decide(client, review, "skills").status_code == 409
    pref = memory.apply(db, user_id, [location()], 0)[0]
    db.commit()
    assert client.delete(f"/api/v1/preferences/{pref['id']}?expected_revision=1").status_code == 200
    assert client.get(f"/api/v1/resume/reviews/{review['id']}").status_code == 404


def test_resume_lab_refuses_real_profiles(client, db, user_id):
    from app.models import Profile

    profile = db.get(Profile, user_id)
    profile.data = {**profile.data, "synthetic": False}
    db.commit()
    response = client.post("/api/v1/resume/reviews", json={"job_id": "syn-001"})
    assert response.status_code == 422 and response.json()["error"]["code"] == "synthetic_only"


def test_data_export_is_complete_beyond_recent_review_limit(client, db, user_id):
    original = create(client)
    row = db.get(ResumeReview, original["id"])
    for _ in range(31):
        db.add(ResumeReview(user_id=user_id, data=deepcopy(row.data)))
    db.commit()
    assert len(client.get("/api/v1/resume/reviews").json()["reviews"]) == 30
    assert len(client.get("/api/v1/data/export").json()["resume_reviews"]) == 32
