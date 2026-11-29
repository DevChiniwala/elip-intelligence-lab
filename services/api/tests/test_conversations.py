from sqlalchemy import select

from app import agents, conversations, memory
from app.db import uid
from app.errors import DomainError
from app.models import Message
from app.seed import seed
from tests.test_memory import location


def thread(client):
    result = client.post("/api/v1/conversations")
    assert result.status_code == 200
    return result.json()["id"]


def send(client, conversation_id, scope="remember", text="Remote only", revision=0, **kwargs):
    return client.post(
        f"/api/v1/conversations/{conversation_id}/turns",
        json={
            "scope": scope,
            "text": text,
            "expected_revision": revision,
            **kwargs,
        },
    )


def test_durable_draft_preview_commit_and_source(client):
    cid = thread(client)
    draft = send(client, cid).json()
    assert draft["draft_status"] == "draft"
    assert not client.get("/api/v1/preferences").json()["preferences"]
    restored = client.get(f"/api/v1/conversations/{cid}").json()["messages"][0]
    assert restored["preferences"] == draft["preferences"]
    preview = client.post(f"/api/v1/conversations/{cid}/messages/{draft['id']}/preview").json()
    assert preview["before"] and preview["after"]
    assert client.post(f"/api/v1/matches/preview/{preview['id']}/commit").status_code == 200
    pref = client.get("/api/v1/preferences").json()["preferences"][0]
    assert pref["source_reference"] == f"message:{draft['id']}"
    reread = client.get(f"/api/v1/conversations/{cid}").json()
    assert reread["messages"][0]["draft_status"] == "committed"
    assert client.post(f"/api/v1/conversations/{cid}/messages/{draft['id']}/preview").status_code == 409


def test_search_context_is_one_turn_and_result_can_be_saved(client, db, user_id):
    memory.apply(db, user_id, [location()], 0)
    db.commit()
    cid = thread(client)
    narrowed = send(
        client, cid, "search", "Applied AI python", 1, context={"work_locations": ["bengaluru"]}
    ).json()
    assert narrowed["matches"]["results"]
    assert all(
        item["job"]["work_mode"] == "remote" and item["job"]["location"] == "bengaluru"
        for item in narrowed["matches"]["results"]
    )
    fresh = send(client, cid, "search", "Applied AI python", 1).json()
    assert fresh["matches"]["results"]
    assert fresh["matches"]["eligible_count"] > narrowed["matches"]["eligible_count"]
    assert fresh["matches"]["search_context"]["work_locations"] == []
    assert client.get("/api/v1/preferences").json()["revision"] == 1
    match = fresh["matches"]["results"][0]
    saved = client.post(
        "/api/v1/applications",
        json={
            "job_id": match["job"]["id"],
            "match_result_id": match["match_result_id"],
        },
    ).json()
    assert saved["original_match"]["revision"] == 1
    assert (
        client.get(f"/api/v1/conversations/{cid}").json()["messages"][0]["matches"]["results"]
        == narrowed["matches"]["results"]
    )


def test_recall_uses_active_state_without_promoting_a_draft(client, db, user_id):
    memory.apply(db, user_id, [location()], 0)
    db.commit()
    cid = thread(client)
    send(client, cid, text="I am open to remote or Bengaluru roles.", revision=1)
    result = send(client, cid, "recall", "Show saved memory", 1).json()
    assert result["remembered_preferences"][0]["value"] == ["remote"]
    assert result["base_revision"] == 1


def test_stale_draft_cannot_rebase_on_newer_memory(client, db, user_id):
    cid = thread(client)
    draft = send(client, cid).json()
    memory.apply(db, user_id, [location(["remote", "bengaluru"])], 0)
    db.commit()
    assert client.get(f"/api/v1/conversations/{cid}").json()["messages"][0]["draft_status"] == "stale"
    result = client.post(f"/api/v1/conversations/{cid}/messages/{draft['id']}/preview")
    assert result.status_code == 409 and result.json()["error"]["code"] == "stale_draft"
    assert send(client, cid).status_code == 409


def test_clarification_cannot_be_previewed_and_scopes_validate(client):
    cid = thread(client)
    draft = send(client, cid, text="Maybe relocate").json()
    assert draft["clarification"]
    assert client.post(f"/api/v1/conversations/{cid}/messages/{draft['id']}/preview").status_code == 409
    assert send(client, cid, context={"work_locations": ["remote"]}).status_code == 422
    assert send(client, cid, text=" ").status_code == 422
    assert send(client, cid, "search", "x" * 501).status_code == 422
    assert (
        client.post(
            f"/api/v1/conversations/{cid}/turns", json={"scope": "remember", "text": "Remote only"}
        ).status_code
        == 422
    )


def test_foreign_conversations_are_checked_before_provider(client, db, monkeypatch):
    other = "other-" + uid()
    seed(db, other)
    foreign = conversations.create(db, other)["id"]
    db.commit()

    def never_call():
        raise AssertionError("Provider must not run for another tenant's conversation")

    monkeypatch.setattr(agents, "provider", never_call)
    assert send(client, foreign).status_code == 404
    assert client.get(f"/api/v1/conversations/{foreign}").status_code == 404
    assert (
        client.post(
            "/api/v1/conversations/messages", json={"conversation_id": foreign, "text": "Remote only"}
        ).status_code
        == 404
    )
    assert not client.get("/api/v1/conversations").json()["conversations"]


def test_wrong_thread_message_and_provider_failure_roll_back(client, db, monkeypatch):
    cid, other = thread(client), thread(client)
    draft = send(client, cid).json()
    assert client.post(f"/api/v1/conversations/{other}/messages/{draft['id']}/preview").status_code == 404

    class Unavailable:
        async def extract(self, text, context=None):
            raise DomainError(503, "provider_unavailable", "Unavailable; no preferences changed.")

    monkeypatch.setattr(agents, "provider", lambda: Unavailable())
    assert send(client, other).status_code == 503
    assert client.get(f"/api/v1/conversations/{other}").json()["messages"] == []
    assert len(db.scalars(select(Message)).all()) >= 1


def test_cancellation_and_privacy_redact_draft_and_thread_title(client, db, user_id):
    memory.apply(db, user_id, [location()], 0)
    db.commit()
    cid = thread(client)
    draft = send(client, cid, text="I am open to remote or Bengaluru roles.", revision=1).json()
    preview = client.post(f"/api/v1/conversations/{cid}/messages/{draft['id']}/preview").json()
    assert client.delete(f"/api/v1/matches/preview/{preview['id']}").status_code == 200
    assert client.get(f"/api/v1/conversations/{cid}").json()["messages"][0]["draft_status"] == "cancelled"
    pref = client.get("/api/v1/preferences").json()["preferences"][0]
    assert client.delete(f"/api/v1/preferences/{pref['id']}?expected_revision=1").status_code == 200
    result = client.get(f"/api/v1/conversations/{cid}").json()["messages"][0]
    assert result["text"] == "[removed by privacy request]" and "preferences" not in result
    assert (
        client.get("/api/v1/conversations").json()["conversations"][0]["title"]
        == "[removed by privacy request]"
    )
