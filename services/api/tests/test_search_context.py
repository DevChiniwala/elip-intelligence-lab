from copy import deepcopy

import pytest
from sqlalchemy import select

from app import matching, memory
from app.models import MatchRun
from app.schemas import SearchContext, SearchExclusion
from app.seed import PROFILE, corpus
from tests.test_memory import location


def test_search_context_never_writes_memory_and_does_not_leak(client, db, user_id):
    memory.apply(db, user_id, [location(["remote", "bengaluru"])], 0)
    db.commit()
    before = client.get("/api/v1/preferences").json()
    narrowed = client.post(
        "/api/v1/matches/search",
        json={
            "limit": 240,
            "context": {
                "work_locations": ["bengaluru"],
                "exclusions": [{"term": "frontend", "constraint_type": "hard"}],
            },
        },
    ).json()
    assert narrowed["results"]
    assert all(row["job"]["location"] == "bengaluru" for row in narrowed["results"])
    assert all("frontend" not in matching.job_text(row["job"]).lower() for row in narrowed["results"])
    assert client.get("/api/v1/preferences").json() == before
    fresh = client.post("/api/v1/matches/search", json={"limit": 240}).json()
    assert fresh["eligible_count"] > narrowed["eligible_count"]
    assert fresh["search_context"] == {"work_locations": [], "exclusions": []}
    assert fresh["revision"] == before["revision"]
    run = db.get(MatchRun, narrowed["run_id"])
    assert run.metadata_json["search_context"]["work_locations"] == ["bengaluru"]
    assert all(p["id"] != "search-context:work_location" for p in run.metadata_json["preferences"])


def test_temporary_context_cannot_relax_saved_hard_constraint(db, user_id):
    memory.apply(db, user_id, [location()], 0)
    result = matching.search(db, user_id, "AI", 240, SearchContext(work_locations=["bengaluru"]))
    assert all(
        row["job"]["work_mode"] == "remote" and row["job"]["location"] == "bengaluru"
        for row in result["results"]
    )
    assert memory.active(db, user_id)[0]["value"] == ["remote"]


def test_soft_negative_is_bounded_reversible_and_explained():
    jobs = deepcopy(corpus())
    before = matching.rank(jobs, [], PROFILE, "frontend AI")
    context = SearchContext(exclusions=[SearchExclusion(term="frontend")])
    after = matching.rank(jobs, [], PROFILE, "frontend AI", search_context=context)
    old = {row["job"]["id"]: row["score"] for row in before["results"]}
    assert len(before["results"]) == len(after["results"])
    affected = []
    for row in after["results"]:
        adjustments = row["explanation"]["search_context_adjustments"]
        expected = 5 if "frontend" in matching.tokens(matching.job_text(row["job"])) else 0
        assert row["score"] == pytest.approx(max(0, old[row["job"]["id"]] - expected), abs=0.01)
        assert adjustments["deduction_points"] == expected
        if expected:
            affected.append(row)
    assert affected
    assert [
        (r["job"]["id"], r["score"]) for r in matching.rank(jobs, [], PROFILE, "frontend AI")["results"]
    ] == [(r["job"]["id"], r["score"]) for r in before["results"]]


def test_negative_terms_are_whole_tokens_and_capped():
    job = deepcopy(corpus()[30])
    job["description"] = "django python agents infrastructure backend"
    job["title"], job["focus"] = "Engineer", "backend"
    context = SearchContext(
        exclusions=[
            SearchExclusion(term=term) for term in ["go", "python", "agents", "infrastructure", "backend"]
        ]
    )
    row = matching.rank([job], [], PROFILE, "python", search_context=context)["results"][0]
    assert "go" not in row["explanation"]["search_context_adjustments"]["matched_negative_terms"]
    assert row["explanation"]["search_context_adjustments"]["deduction_points"] == 15


def test_hard_exclusion_beats_unknown_location():
    job = deepcopy(corpus()[30])
    job.update(description="Build frontend experiences", location=None, work_mode=None, expired=False)
    context = SearchContext(
        work_locations=["remote"], exclusions=[SearchExclusion(term="frontend", constraint_type="hard")]
    )
    result = matching.rank([job], [], PROFILE, "AI", search_context=context)
    assert not result["results"] and not result["needs_verification"]
    assert "conflict:search_context:excluded_term:frontend" in result["excluded"][0]["reasons"]


def test_negative_explanation_cites_actual_fields_not_an_unrelated_description():
    job = deepcopy(corpus()[30])
    job.update(title="Frontend Engineer", description="Build infrastructure", focus="backend", expired=False)
    context = SearchContext(exclusions=[SearchExclusion(term="frontend")])
    result = matching.rank([job], [], PROFILE, "AI", search_context=context)["results"][0]
    assert result["explanation"]["search_context_adjustments"]["job_references"] == [f"job:{job['id']}:title"]
    for mode in ["lexical", "hybrid"]:
        baseline = matching.rank([job], [], PROFILE, "AI", mode=mode, search_context=context)["results"][0]
        assert baseline["explanation"]["search_context_adjustments"]["deduction_points"] == 0


@pytest.mark.parametrize(
    "context",
    [
        {"work_locations": [" "]},
        {"exclusions": [{"term": "++"}]},
        {"exclusions": [{"term": "frontend"}, {"term": " FRONTEND "}]},
        {"exclusions": [{"term": "frontend", "source_type": "inferred"}]},
    ],
)
def test_invalid_context_is_rejected(client, context):
    assert client.post("/api/v1/matches/search", json={"context": context}).status_code == 422


def test_saved_recommendation_retains_context_without_promoting_it(client, db, user_id):
    result = client.post(
        "/api/v1/matches/search", json={"context": {"exclusions": [{"term": "frontend"}]}}
    ).json()["results"][0]
    saved = client.post(
        "/api/v1/applications",
        json={"job_id": result["job"]["id"], "match_result_id": result["match_result_id"]},
    ).json()
    assert saved["original_match"]["search_context"]["exclusions"][0]["term"] == "frontend"
    assert memory.revision(db, user_id) == 0
    assert not memory.active(db, user_id)
    assert db.scalar(select(MatchRun).where(MatchRun.user_id == user_id))
