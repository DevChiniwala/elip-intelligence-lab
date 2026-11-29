"""Regression contracts for vocabulary, temporal facts and source-cited recall."""

import asyncio
from datetime import timedelta

import httpx
import pytest
from sqlalchemy import func, select

from app import agents, career_memory, matching, memory, memory_search, vocabulary
from app.config import settings
from app.db import now, uid
from app.errors import DomainError
from app.models import CareerItem, CareerItemVersion, Conversation, Job, MemoryDocument, Message, Profile
from app.schemas import CareerItemInput, PreferenceInput, PreviewInput
from app.seed import corpus, seed


def item(text="I built a telemetry project using Kubernetes", **kwargs):
    return CareerItemInput(
        kind=kwargs.pop("kind", "project"),
        title=kwargs.pop("title", "Telemetry project"),
        text=text,
        terms=kwargs.pop("terms", ["kubernetes"]),
        source_text=text,
        **kwargs,
    )


def save(db, user_id, items=None, changes=None):
    preview = matching.preview(
        db,
        user_id,
        PreviewInput(
            expected_revision=memory.revision(db, user_id), changes=changes or [], item_operations=items or []
        ),
    )
    result = matching.commit(db, user_id, preview["id"])
    db.commit()
    return result


@pytest.mark.parametrize(
    "text,category,values,operation,strength",
    [
        ("MLOps roles only", "preferred_roles", ["mlops"], "replace", "hard"),
        ("I enjoy k8s and Terraform", "technical_interests", ["kubernetes", "terraform"], "add", "soft"),
        ("I prefer PostgreSQL and C++", "technical_interests", ["postgresql", "c++"], "add", "soft"),
        ("I prefer C# and .NET", "technical_interests", ["c#", ".net"], "add", "soft"),
        (
            "I enjoy Node.js and React Native",
            "technical_interests",
            ["node.js", "react native"],
            "add",
            "soft",
        ),
        ("I enjoy ReAct agents", "technical_interests", ["react agent pattern"], "add", "soft"),
        ("Also include Pune", "work_location", ["pune"], "add", "soft"),
        ("Remove Docker", "technical_interests", ["docker"], "remove", "soft"),
        ("I need minimum 27.5 LPA", "compensation", ["2750000"], "replace", "hard"),
    ],
)
def test_value_operation_strength(text, category, values, operation, strength):
    extraction = agents.extract_demo(text)
    change = next(p for p in extraction.preferences if p.category == category)
    assert set(change.value) == set(values)
    assert (change.operation, change.constraint_type) == (operation, strength)
    assert change.source_text in text


def test_clause_local_strength_and_ambiguous_qualifications():
    result = agents.extract_demo("I prefer Python; backend roles only")
    assert {p.category: p.constraint_type for p in result.preferences} == {
        "technical_interests": "soft",
        "preferred_roles": "hard",
    }
    assert not vocabulary.find("I want to go home", "skill")
    assert not vocabulary.equivalent_overlap("react", "ReAct agents")
    assert vocabulary.equivalent_overlap("k8s", "kubernetes")
    assert not vocabulary.equivalent_overlap("kubernetes", "docker")


def test_catalog_pool_and_preservation(db, user_id):
    assert len(vocabulary.catalog()["concepts"]) >= 300
    assert len([c for c in vocabulary.catalog()["concepts"] if c["kind"] == "role"]) == 40
    assert db.scalar(select(func.count(Job.id))) == 840
    old = db.get(Job, "syn-030").data
    assert old == corpus()[30]
    seed(db, user_id)
    assert db.scalar(select(func.count(Job.id))) == 840


def test_add_remove_history_and_retirement(db, user_id, client):
    base = PreferenceInput(
        category="work_location", value=["remote"], constraint_type="hard", source_text="Remote only"
    )
    memory.apply(db, user_id, [base], 0)
    old = memory.active(db, user_id)[0]
    update = agents.extract_demo("I am open to Bangalore", {"preferences": [old]}).preferences
    save(db, user_id, changes=update)
    assert memory.active(db, user_id)[0]["value"] == ["remote", "bengaluru"]
    assert memory.active(db, user_id)[0]["constraint_type"] == "hard"
    save(
        db,
        user_id,
        changes=[base.model_copy(update={"operation": "remove", "value": ["remote", "bengaluru"]})],
    )
    assert not memory.active(db, user_id)
    assert memory.history(db, user_id, old["id"])[0]["status"] == "retracted"
    retired = memory.history(db, user_id, old["id"])[0]
    assert (
        len(
            memory.active(
                db, user_id, known_at=__import__("datetime").datetime.fromisoformat(old["recorded_at"])
            )
        )
        == 1
    )
    save(db, user_id, changes=[base])
    restored = client.post(
        f"/api/v1/preferences/{old['id']}/restore",
        json={"version_id": retired["version_id"], "expected_revision": 4},
    )
    assert restored.status_code == 200
    assert client.post(f"/api/v1/matches/preview/{restored.json()['id']}/commit").status_code == 200
    assert not memory.active(db, user_id)


def test_explicit_experience_and_learning_are_separate():
    learned = agents.extract_demo("I am learning Kubernetes").items[0]
    used = agents.extract_demo("I have experience with Kubernetes").items[0]
    assert learned.claim_type == "learning" and used.claim_type == "experienced"
    profile = {"skills": []}
    learning = career_memory.profile_context(profile, [{**learned.model_dump(), "id": "learn"}])
    experienced = career_memory.profile_context(profile, [{**used.model_dump(), "id": "used"}])
    assert not learning["skills"] and experienced["skills"] == ["kubernetes"]


@pytest.mark.parametrize(
    "text",
    [
        "I have no experience with Kubernetes",
        "I am not experienced in Kubernetes",
        "I have never worked with Kubernetes",
        "I am not proficient in Kubernetes",
        "I want to learn Kubernetes",
    ],
)
def test_skill_gaps_and_learning_are_not_qualifications_or_hard_bans(text):
    extracted = agents.extract_demo(text)
    assert extracted.items and not extracted.preferences
    assert extracted.items[0].claim_type != "experienced"
    assert extracted.items[0].kind != "avoidance"
    profile = career_memory.profile_context(
        {"skills": []}, [{**extracted.items[0].model_dump(), "id": "gap"}]
    )
    assert not profile["skills"]
    if "learn" not in text:
        assert not profile["_intent_sources"]


def test_conjoined_first_person_clauses_keep_qualification_scope():
    extracted = agents.extract_demo("I have experience with Python and I am learning Kubernetes")
    assert [(item.terms, item.claim_type) for item in extracted.items] == [
        (["python"], "experienced"),
        (["kubernetes"], "learning"),
    ]


def test_shared_preview_isolation_cancellation_and_commit(client, db, user_id):
    proposed = item().model_dump(mode="json")
    change = {"category": "technical_interests", "value": ["k8s"], "source_text": "I prefer k8s"}
    request = {"expected_revision": 0, "changes": [change], "item_operations": [proposed]}
    first = client.post("/api/v1/matches/preview", json=request).json()
    assert first["proposed_items"] and not career_memory.active(db, user_id)
    assert client.delete(f"/api/v1/matches/preview/{first['id']}").status_code == 200
    assert memory.revision(db, user_id) == 0
    preview = client.post("/api/v1/matches/preview", json=request).json()
    committed = client.post(f"/api/v1/matches/preview/{preview['id']}/commit").json()
    assert committed["revision"] == 1
    assert len(memory.active(db, user_id)) == len(career_memory.active(db, user_id)) == 1
    assert memory.active(db, user_id)[0]["value"] == ["kubernetes"]


def test_temporal_item_edit_retract_restore_and_expiration(db, user_id):
    save(db, user_id, [item()])
    original = career_memory.active(db, user_id)[0]
    stamp = __import__("datetime").datetime.fromisoformat(original["recorded_at"])
    edit = item(
        "I built a telemetry project using Kubernetes and Prometheus",
        id=original["id"],
        operation="update",
        terms=["kubernetes", "prometheus"],
    )
    save(db, user_id, [edit])
    assert "Prometheus" in career_memory.active(db, user_id)[0]["text"]
    assert career_memory.active(db, user_id, valid_at=stamp, known_at=stamp)[0]["text"] == original["text"]
    save(db, user_id, [edit.model_copy(update={"operation": "retract"})])
    assert not career_memory.active(db, user_id)
    save(db, user_id, [edit.model_copy(update={"valid_to": now() + timedelta(hours=1)})])
    assert career_memory.active(db, user_id)
    assert not career_memory.active(db, user_id, valid_at=now() + timedelta(hours=2))
    history = career_memory.history(db, user_id, original["id"])
    assert [v["version"] for v in history] == [4, 3, 2, 1]


def test_repeated_fact_merges_identity_and_provenance(db, user_id):
    save(db, user_id, [item(source_reference="message:first")])
    save(db, user_id, [item(source_reference="message:second")])
    records = career_memory.active(db, user_id)
    assert len(records) == 1 and records[0]["version"] == 2
    assert len(records[0]["provenance"]) == 2


def test_stale_catalog_item_and_concurrent_guards(db, user_id, monkeypatch):
    draft = matching.preview(db, user_id, PreviewInput(expected_revision=0, item_operations=[item()]))
    monkeypatch.setattr(vocabulary, "identity", lambda: "changed")
    with pytest.raises(DomainError, match="Vocabulary"):
        matching.commit(db, user_id, draft["id"])


def test_item_revision_invalidates_other_preview_and_rolls_back(client, db, user_id):
    first = matching.preview(db, user_id, PreviewInput(expected_revision=0, item_operations=[item()]))
    second = matching.preview(
        db,
        user_id,
        PreviewInput(expected_revision=0, item_operations=[item("I built another Kubernetes project")]),
    )
    db.commit()
    assert client.post(f"/api/v1/matches/preview/{first['id']}/commit").status_code == 200
    response = client.post(f"/api/v1/matches/preview/{second['id']}/commit")
    assert response.status_code == 409
    assert memory.revision(db, user_id) == 1 and len(career_memory.active(db, user_id)) == 1


def test_hard_avoidance_and_missing_evidence(db, user_id):
    exclusion = item(
        "Never show frontend roles",
        kind="avoidance",
        title="Exclude frontend",
        terms=["frontend"],
        target="role",
        constraint_type="hard",
    )
    save(db, user_id, [exclusion])
    result = matching.search(db, user_id, "frontend", 240)
    assert all("Frontend" not in row["job"]["title"] for row in result["results"])
    assert any(row["job"]["title"] == "Frontend Engineer" for row in result["excluded"])
    unknown = {**corpus()[1], "industry": None}
    prefs = career_memory.constraints(
        [{**exclusion.model_dump(), "id": "negative", "target": "industry", "terms": ["fintech"]}]
    )
    assert matching.constraints(unknown, prefs)[1] == ["unknown:excluded_term"]


def test_recall_sources_aliases_history_and_no_fabrication(db, user_id):
    save(db, user_id, [item()])
    current = career_memory.active(db, user_id)[0]
    recalled = memory_search.search(db, user_id, "k8s")
    assert recalled["results"][0]["record_id"] == current["id"]
    assert recalled["results"][0]["quote"] == current["source_text"]
    assert recalled["index"]["complete"]
    assert memory_search.rebuild(db, user_id)["updated"] == 0
    save(
        db,
        user_id,
        [item("I built a Python data tool", id=current["id"], operation="update", terms=["python"])],
    )
    assert not memory_search.search(db, user_id, "Kubernetes")["results"]
    historical = memory_search.search(db, user_id, "Kubernetes", "history")["results"]
    assert historical and historical[0]["state"] == "historical"
    assert not memory_search.search(db, user_id, "unmentioned-term-xyzzq")["results"]


def test_cross_conversation_recall_does_not_promote_drafts(client, db, user_id):
    first = client.post("/api/v1/conversations").json()["id"]
    draft = client.post(
        f"/api/v1/conversations/{first}/turns",
        json={"text": "I built a ledger using Rust", "scope": "remember", "expected_revision": 0},
    ).json()
    assert draft["items"] and not career_memory.active(db, user_id)
    second = client.post("/api/v1/conversations").json()["id"]
    recalled = client.post(
        f"/api/v1/conversations/{second}/turns",
        json={"scope": "recall", "text": "Rust ledger", "recall_scope": "conversations"},
    ).json()
    assert recalled["memory_results"]["results"][0]["record_id"] == first
    assert recalled["memory_results"]["results"][0]["state"] == "conversation evidence"
    assert not recalled["remembered_preferences"] and memory.revision(db, user_id) == 0


def test_targeted_chat_uses_context_and_items_after_restart(client, factory, db, user_id):
    save(db, user_id, [item()])
    memory.apply(
        db,
        user_id,
        [
            PreferenceInput(
                category="work_location", value=["remote"], constraint_type="hard", source_text="Remote only"
            )
        ],
        1,
    )
    db.commit()
    thread = client.post("/api/v1/conversations").json()["id"]
    draft = client.post(
        f"/api/v1/conversations/{thread}/turns",
        json={"text": "I am open to Bangalore", "scope": "remember", "expected_revision": 2},
    ).json()
    assert draft["preferences"][0]["operation"] == "add"
    with factory() as fresh:
        assert career_memory.active(fresh, user_id)[0]["title"] == "Telemetry project"
        assert memory_search.search(fresh, user_id, "k8s")["results"]


def test_item_privacy_erases_index_export_and_snapshots(client, db, user_id):
    save(db, user_id, [item("I built SecretSyntheticProject using Kubernetes")])
    record = career_memory.active(db, user_id)[0]
    matching.search(db, user_id, "Kubernetes")
    memory_search.rebuild(db, user_id)
    db.commit()
    assert client.get("/api/v1/data/export").json()["career_items"]
    assert client.delete(f"/api/v1/memory/items/{record['id']}?expected_revision=1").status_code == 200
    assert db.get(CareerItem, record["id"]) is None
    assert not db.scalar(select(CareerItemVersion).where(CareerItemVersion.item_id == record["id"]))
    assert not db.scalar(select(MemoryDocument).where(MemoryDocument.user_id == user_id))
    assert "SecretSyntheticProject" not in client.get("/api/v1/data/export").text
    assert not client.get("/api/v1/memory/search?q=SecretSyntheticProject&scope=all").json()["results"]


def test_new_memory_tenant_isolation(client, db, user_id):
    other = "other-" + uid()
    seed(db, other)
    save(db, other, [item()])
    foreign = career_memory.active(db, other)[0]
    assert client.get(f"/api/v1/memory/items/{foreign['id']}/history").status_code == 404
    assert client.delete(f"/api/v1/memory/items/{foreign['id']}?expected_revision=0").status_code == 404
    assert not client.get("/api/v1/memory/search?q=Kubernetes&scope=all").json()["results"]
    request = PreviewInput(expected_revision=0, item_operations=[item(id=foreign["id"], operation="update")])
    with pytest.raises(DomainError):
        matching.preview(db, user_id, request)


def test_message_and_conversation_cursor_pagination(client, db, user_id):
    thread = Conversation(user_id=user_id)
    db.add(thread)
    db.flush()
    stamp = now()
    for index in range(75):
        db.add(
            Message(
                user_id=user_id,
                conversation_id=thread.id,
                text=f"Synthetic older note {index}",
                extraction={},
                created_at=stamp + timedelta(microseconds=index),
            )
        )
    db.commit()
    first = client.get(f"/api/v1/conversations/{thread.id}?limit=30").json()
    second = client.get(f"/api/v1/conversations/{thread.id}?limit=30&before={first['next_cursor']}").json()
    third = client.get(f"/api/v1/conversations/{thread.id}?limit=30&before={second['next_cursor']}").json()
    assert len(first["messages"]) == len(second["messages"]) == 30 and len(third["messages"]) == 15
    assert not third["next_cursor"]
    assert len({m["id"] for page in [first, second, third] for m in page["messages"]}) == 75
    for _ in range(3):
        client.post("/api/v1/conversations")
    page = client.get("/api/v1/conversations?limit=2").json()
    older = client.get("/api/v1/conversations?limit=2&before=" + page["next_cursor"]).json()
    assert len({t["id"] for p in [page, older] for t in p["conversations"]}) == 4


def test_memory_changes_are_grounded_in_real_versions(db, user_id):
    save(db, user_id, [item("I have experience with Kubernetes", kind="skill", claim_type="experienced")])
    record = career_memory.active(db, user_id)[0]
    result = matching.search(db, user_id, "Kubernetes", 240)
    evidence = [
        e
        for r in result["results"]
        for e in r["explanation"]["memory_evidence"]
        if e["claim"].startswith("Self-reported")
    ]
    assert evidence and all(e["reference"] == f"memory:{record['id']}" for e in evidence)
    assert all("proposed:" not in e["reference"] for e in evidence)
    profile = db.get(Profile, user_id).data
    assert "kubernetes" not in profile["skills"]


def test_live_adapter_rejects_experience_invention(monkeypatch):
    import json

    monkeypatch.setattr(settings(), "openai_api_key", "synthetic-test-only")

    async def post(*args, **kwargs):
        result = {
            "items": [
                item("I am learning Kubernetes", kind="skill", claim_type="experienced").model_dump(
                    mode="json"
                )
            ]
        }
        return httpx.Response(
            200,
            request=httpx.Request("POST", "https://api.openai.com/v1/chat/completions"),
            json={"choices": [{"message": {"content": json.dumps(result)}}]},
        )

    monkeypatch.setattr(httpx.AsyncClient, "post", post)
    with pytest.raises(DomainError, match="invalid evidence"):
        asyncio.run(agents.OpenAIProvider().extract("I am learning Kubernetes"))


def test_atomic_item_failure_rolls_back_preference_and_revision(client, db, user_id, monkeypatch):
    request = PreviewInput(
        expected_revision=0,
        changes=[
            PreferenceInput(category="technical_interests", value=["python"], source_text="I like Python")
        ],
        item_operations=[item()],
    )
    preview = matching.preview(db, user_id, request)
    db.commit()

    def fail(*args, **kwargs):
        raise DomainError(503, "fixture_failure", "Synthetic storage failure")

    monkeypatch.setattr(career_memory, "apply", fail)
    assert client.post(f"/api/v1/matches/preview/{preview['id']}/commit").status_code == 503
    assert memory.revision(db, user_id) == 0
    assert not memory.active(db, user_id) and not career_memory.active(db, user_id)


def test_index_reconciliation_catalog_and_cursor_validation(client, db, user_id):
    save(db, user_id, [item()])
    lookup = client.get("/api/v1/memory/vocabulary?q=k8s&kind=skill").json()
    assert lookup["concepts"][0]["value"] == "kubernetes"
    assert client.get("/api/v1/memory/vocabulary?limit=0").status_code == 422
    assert client.get("/api/v1/memory/search?q=k8s&scope=private").status_code == 422
    assert client.post("/api/v1/memory/reindex").json()["complete"]
    record = db.scalar(select(MemoryDocument).where(MemoryDocument.user_id == user_id))
    record.model_id = "old-unusable-model"
    db.flush()
    assert memory_search.search(db, user_id, "Kubernetes")["index"]["updated"] == 1


def test_durable_soft_negative_changes_scores_without_excluding(db, user_id):
    baseline = matching.search(db, user_id, "frontend", 240)
    before = next(row for row in baseline["results"] if row["job"]["id"] == "syn-001")
    save(
        db,
        user_id,
        [
            item(
                "I prefer fewer frontend roles",
                kind="avoidance",
                title="Less frontend",
                terms=["frontend"],
                target="role",
            )
        ],
    )
    after = next(
        row
        for row in matching.search(db, user_id, "frontend", 240)["results"]
        if row["job"]["id"] == "syn-001"
    )
    assert before["score"] - after["score"] == pytest.approx(5, abs=0.01)
    assert after["explanation"]["memory_adjustments"]["avoidance_ids"]


def test_expired_items_and_safe_clauses_remain_separate(db, user_id):
    parsed = agents.extract_demo("Maybe move cities; I enjoy Kubernetes")
    assert parsed.issues and parsed.preferences and not parsed.clarification
    assert parsed.preferences[0].value == ["kubernetes"]
    save(db, user_id, [item(valid_to=now() + timedelta(hours=1))])
    record = db.scalar(select(CareerItemVersion).where(CareerItemVersion.user_id == user_id))
    record.valid_to = now() - timedelta(seconds=1)
    db.flush()
    assert not memory_search.search(db, user_id, "k8s")["results"]
    assert memory_search.search(db, user_id, "k8s", "history")["results"][0]["state"] == "expired"


def test_adding_to_temporary_preference_keeps_expiry(db, user_id):
    expiry = now() + timedelta(days=5)
    original = PreferenceInput(
        category="work_location",
        value=["remote"],
        constraint_type="hard",
        source_text="Remote for five days",
        valid_to=expiry,
    )
    memory.apply(db, user_id, [original], 0)
    memory.apply(
        db,
        user_id,
        [original.model_copy(update={"value": ["bengaluru"], "operation": "add", "valid_to": None})],
        1,
    )
    assert memory.active(db, user_id)[0]["valid_to"] == expiry.isoformat()
