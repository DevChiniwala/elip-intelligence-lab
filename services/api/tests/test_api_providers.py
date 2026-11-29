import asyncio
import json

import httpx
import pytest

from app import agents, applications, memory
from app.config import settings
from app.db import uid
from app.errors import DomainError
from app.main import app, limits, tenant
from app.schemas import ApplicationInput
from app.seed import seed
from tests.test_memory import location


@pytest.mark.parametrize("mode", ["timeout", "malformed", "unavailable", "ungrounded"])
def test_live_provider_failure_safely(monkeypatch, mode):
    monkeypatch.setattr(settings(), "openai_api_key", "synthetic-test-key")

    async def post(*args, **kwargs):
        request = httpx.Request("POST", "https://api.openai.com/v1/chat/completions")
        if mode == "timeout":
            raise httpx.ReadTimeout("test timeout", request=request)
        if mode == "unavailable":
            return httpx.Response(503, request=request)
        content = (
            "this is malformed JSON"
            if mode == "malformed"
            else json.dumps(
                {
                    "preferences": [
                        {
                            "category": "work_location",
                            "value": ["remote"],
                            "source_text": "invented provenance",
                        }
                    ]
                }
            )
        )
        return httpx.Response(200, request=request, json={"choices": [{"message": {"content": content}}]})

    monkeypatch.setattr(httpx.AsyncClient, "post", post)
    with pytest.raises(DomainError) as exc:
        asyncio.run(agents.OpenAIProvider().extract("Remote only"))
    assert exc.value.status in [503, 504]


def test_provider_missing_key_and_unknown(monkeypatch):
    monkeypatch.setattr(settings(), "openai_api_key", "")
    with pytest.raises(DomainError):
        asyncio.run(agents.OpenAIProvider().extract("Remote only"))
    monkeypatch.setattr(settings(), "llm_provider", "missing")
    with pytest.raises(DomainError):
        agents.provider()


def test_live_provider_validated_schema_and_usage(monkeypatch):
    monkeypatch.setattr(settings(), "openai_api_key", "fabricated-test-only")

    async def post(*args, **kwargs):
        format = kwargs["json"]["response_format"]
        assert format["type"] == "json_schema" and format["json_schema"]["strict"]
        result = agents.extract_demo("Remote only").model_dump(mode="json")
        return httpx.Response(
            200,
            request=httpx.Request("POST", args[1]),
            json={"choices": [{"message": {"content": json.dumps(result)}}], "usage": {"total_tokens": 42}},
        )

    monkeypatch.setattr(httpx.AsyncClient, "post", post)
    result = asyncio.run(agents.OpenAIProvider().extract("Remote only"))
    assert result.mode == "live_openai_validated_json" and result._token_usage["total_tokens"] == 42


def test_tenant_isolation_on_every_record_type(client, db, user_id):
    other = "other-" + uid()
    seed(db, other)
    pref = memory.apply(db, other, [location()], 0)[0]
    application = applications.create(db, other, ApplicationInput(job_id="syn-030"))
    db.commit()
    assert client.get(f"/api/v1/preferences/{pref['id']}/history").status_code == 404
    assert client.get(f"/api/v1/applications/{application['id']}").status_code == 404
    assert not client.get("/api/v1/preferences").json()["preferences"]
    assert not client.get("/api/v1/applications").json()["applications"]


def test_auth_requires_tenant_token(client, db, user_id, monkeypatch):
    app.dependency_overrides.pop(tenant)
    monkeypatch.setattr(settings(), "demo_mode", False)
    monkeypatch.setattr(settings(), "tenant_tokens", json.dumps({user_id: "fixture-token"}))
    assert client.get("/api/v1/preferences").status_code == 401
    assert (
        client.get("/api/v1/preferences", headers={"Authorization": "Bearer fixture-token"}).status_code
        == 200
    )


def test_conversation_and_validation(client):
    response = client.post("/api/v1/conversations/messages", json={"text": "Remote only"})
    assert response.status_code == 200 and response.json()["preferences"]
    assert response.headers["X-Request-ID"]
    assert not client.get("/api/v1/preferences").json()["preferences"]
    assert client.post(
        "/api/v1/conversations/messages",
        json={"text": "Maybe relocate", "conversation_id": response.json()["conversation_id"]},
    ).json()["clarification"]
    assert client.post("/api/v1/conversations/messages", json={"text": ""}).status_code == 422


def test_data_export_and_actual_deletion(client, db, user_id):
    memory.apply(db, user_id, [location()], 0)
    applications.create(db, user_id, ApplicationInput(job_id="syn-030"))
    db.commit()
    exported = client.get("/api/v1/data/export").json()
    assert exported["preferences"] and exported["applications"]
    assert client.request("DELETE", "/api/v1/data", json={"expected_revision": 1}).status_code == 200
    from app.models import User

    assert db.get(User, user_id) is None


def test_evaluation_real_metrics_and_no_mutation(client):
    before = client.get("/api/v1/preferences").json()
    response = client.post("/api/v1/evaluations/run")
    assert response.status_code == 200, response.text
    result = response.json()
    assert result["corpus_size"] == 240 and result["extraction"]["cases"] == 12
    assert all(result["reliability_probes"].values())
    assert result["follow_ups"]["passed"] == result["follow_ups"]["cases"] == 8
    assert all(result["follow_ups"]["probes"].values())
    assert result["systems"][1]["hard_constraint_violation_rate"] == 0
    assert client.get("/api/v1/preferences").json() == before
    assert client.get(f"/api/v1/evaluations/{result['id']}").status_code == 200
    assert client.get("/api/v1/evaluations").json()["runs"]


def test_canonical_end_to_end(client, monkeypatch):
    monkeypatch.setattr(settings(), "demo_mode", True)
    assert client.post("/api/v1/demo/canonical").status_code == 200
    assert client.get("/api/v1/demo").json()["revision"] == 1
    message = client.post(
        "/api/v1/conversations/messages", json={"text": "I am open to remote or Bengaluru roles."}
    ).json()
    preview = client.post(
        "/api/v1/matches/preview", json={"changes": message["preferences"], "expected_revision": 1}
    ).json()
    assert preview["summary"]["newly_eligible"] > 0
    assert client.get("/api/v1/preferences").json()["revision"] == 1
    assert client.post(f"/api/v1/matches/preview/{preview['id']}/commit").status_code == 200
    matches = client.post("/api/v1/matches/search", json={}).json()
    match = next(
        m
        for m in matches["results"]
        if m["job"]["id"] not in ["syn-030", "syn-060", "syn-002", "syn-032", "syn-001", "syn-031", "syn-061"]
    )
    app = client.post(
        "/api/v1/applications",
        json={"job_id": match["job"]["id"], "match_result_id": match["match_result_id"]},
    ).json()
    for stage in ["preparing", "applied", "interviewing"]:
        response = client.post(
            f"/api/v1/applications/{app['id']}/transition",
            json={"new_status": stage, "expected_version": app["version"], "idempotency_key": uid()},
        )
        assert response.status_code == 200, response.text
        app = response.json()
    suggestion = client.get("/api/v1/feedback/suggestions").json()["suggestions"][0]
    feedback_preview = client.post(
        "/api/v1/matches/preview",
        json={"changes": [suggestion["proposal"]], "expected_revision": 2, "suggestion_id": suggestion["id"]},
    ).json()
    assert (
        client.post(
            f"/api/v1/feedback/suggestions/{suggestion['id']}/confirm",
            json={"preview_id": feedback_preview["id"]},
        ).status_code
        == 200
    )
    insights = client.get("/api/v1/insights").json()
    assert insights["confirmed_preference_changes"] == 1 and insights["interview_count"] >= 2
    assert client.post("/api/v1/evaluations/run").status_code == 200
    assert client.post("/api/v1/demo/reset").status_code == 200
    assert not client.get("/api/v1/applications").json()["applications"]


def test_rate_limit_and_diagnostics(client, monkeypatch):
    assert client.get("/health").status_code == 200
    assert client.get("/api/v1/jobs?q=Applied").json()["jobs"]
    assert client.get("/api/v1/diagnostics").status_code == 200
    limits.clear()
    monkeypatch.setattr(settings(), "rate_limit_per_minute", 1)
    assert client.get("/health").status_code == 200
    assert client.get("/health").status_code == 429
