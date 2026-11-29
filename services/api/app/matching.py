import hashlib
import json
from datetime import datetime, timedelta
from time import perf_counter

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app import career_memory, memory, vocabulary
from app.config import settings
from app.db import naive, now, owned
from app.errors import DomainError
from app.models import Job, JobEmbedding, MatchExplanation, MatchResult, MatchRun, Profile, Suggestion
from app.schemas import CareerItemInput, PreferenceInput, PreviewInput, SearchContext
from app.seed import MODEL_ID, embed, tokens

WEIGHTS = {
    "skill_relevance": 0.30,
    "career_intent": 0.30,
    "experience_alignment": 0.10,
    "preference_compatibility": 0.20,
    "job_freshness": 0.10,
}
CONFIG = {
    "version": "heuristic-v3",
    "weights": WEIGHTS,
    "rrf_k": 60,
    "rrf_weight": 0.15,
    "embedding_model": MODEL_ID,
    "negative_term_penalty": 0.05,
    "negative_term_penalty_cap": 0.15,
    "career_context_intent_bonus": 0.2,
    "durable_avoidance_penalty": 0.05,
    "durable_avoidance_penalty_cap": 0.15,
}


def fingerprint(value) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, default=str).encode()).hexdigest()


def job_text(job: dict) -> str:
    return " ".join([job["title"], job["description"], *job["required_skills"], job.get("focus", "")])


def negative_hit(term: str, text: str, kind: str = "keyword") -> bool:
    if kind in {"role", "skill", "industry"}:
        return vocabulary.equivalent_overlap(term, text, kind)
    exact_concepts = {
        c["id"]
        for c in vocabulary.find(term, contextual=False)
        if term.lower() in [alias.lower() for alias in c["aliases"]]
    }
    if exact_concepts:
        return bool(exact_concepts & {c["id"] for c in vocabulary.find(text, contextual=False)})
    required = vocabulary.query_terms(term)
    return bool(required) and required <= vocabulary.terms(text)


def constraints(job: dict, prefs: list[dict]) -> tuple[list[dict], list[str]]:
    evidence, issues = [], []
    if job.get("expired"):
        issues.append("expired")
    for pref in prefs:
        if pref["constraint_type"] != "hard":
            continue
        cat, values = pref["category"], pref["value"]
        actual, satisfied = None, False
        if cat == "work_location":
            actual = {"work_mode": job.get("work_mode"), "location": job.get("location")}
            satisfied = (
                job.get("work_mode") in values
                or job.get("location") is not None
                and vocabulary.normalize(job["location"], "location") in values
            )
            if not satisfied and (job.get("work_mode") is None or job.get("location") is None):
                actual = None
        elif cat == "dealbreakers":
            actual = job.get("salary_min")
            satisfied = actual is not None and ("unpaid" not in values or actual > 0)
        elif cat == "compensation":
            actual = job.get("salary_min")
            satisfied = actual is not None and job.get("currency") == "INR" and actual >= int(values[0])
        elif cat == "preferred_roles":
            actual = job["title"]
            satisfied = any(vocabulary.equivalent_overlap(v, actual, "role") for v in values)
        elif cat == "technical_interests":
            actual = job.get("required_skills")
            satisfied = actual is not None and any(
                vocabulary.equivalent_overlap(v, skill) for v in values for skill in actual
            )
        elif cat == "excluded_term":
            field = {"role": "title", "skill": "required_skills", "industry": "industry"}.get(
                pref.get("target")
            )
            actual = job.get(field) if field else job_text(job)
            candidate = " ".join(actual) if isinstance(actual, list) else actual
            satisfied = candidate is not None and not any(
                negative_hit(v, candidate, pref.get("target", "keyword")) for v in values
            )
        elif cat == "work_authorization" and "sponsorship" in values:
            actual = job.get("visa_sponsorship")
            satisfied = actual is True
        elif cat in ["employment_type", "company_stage", "industry", "work_authorization"]:
            actual = job.get(cat)
            satisfied = actual in values
        else:
            actual = job_text(job)
            satisfied = any(v in actual.lower() for v in values)
        evidence.append(
            {
                "preference_id": pref.get("id", pref["category"]),
                "category": cat,
                "job_ref": f"job:{job['id']}:{cat}",
                "actual": actual,
                "satisfied": bool(satisfied),
            }
        )
        if not satisfied:
            issues.append(f"{'unknown' if actual is None else 'conflict'}:{cat}")
    return evidence, issues


def retrieval(jobs: list[dict], query: str) -> dict:
    query_tokens, vector = set(tokens(query)), embed(query)
    lexical = sorted(jobs, key=lambda j: (-sum(1 for t in tokens(job_text(j)) if t in query_tokens), j["id"]))
    dense = sorted(
        jobs, key=lambda j: (-sum(a * b for a, b in zip(embed(job_text(j)), vector, strict=True)), j["id"])
    )
    return {
        "lexical": [j["id"] for j in lexical],
        "dense": [j["id"] for j in dense],
        "backend": "python_lexical_cosine",
    }


def native_retrieval(session: Session, query: str, jobs: list[dict]) -> dict:
    query = vocabulary.expand(query)
    if session.bind.dialect.name != "postgresql":
        return retrieval(jobs, query)
    expression = func.to_tsvector("english", Job.search_text)
    rank = func.ts_rank_cd(expression, func.plainto_tsquery("english", query))
    ids = [job["id"] for job in jobs]
    lexical = list(session.scalars(select(Job.id).where(Job.id.in_(ids)).order_by(rank.desc(), Job.id)))
    dense = list(
        session.scalars(
            select(JobEmbedding.job_id)
            .where(JobEmbedding.job_id.in_(ids))
            .order_by(JobEmbedding.embedding.cosine_distance(embed(query)), JobEmbedding.job_id)
        )
    )
    return {"lexical": lexical, "dense": dense, "backend": "postgresql_fts_pgvector"}


def rank(
    jobs: list[dict],
    prefs: list[dict],
    profile: dict,
    query: str,
    retrieved: dict | None = None,
    mode: str = "proposed",
    clock: datetime | None = None,
    config: dict | None = None,
    implicit: float = 0,
    search_context: SearchContext | None = None,
) -> dict:
    started = perf_counter()
    config, clock = config or CONFIG, clock or now()
    context = search_context or SearchContext()
    if context.work_locations:
        prefs = [
            *prefs,
            {
                "id": "search-context:work_location",
                "category": "work_location",
                "value": context.work_locations,
                "constraint_type": "hard",
            },
        ]
    retrieved = retrieved or retrieval(jobs, query)
    indexes = [{job_id: i + 1 for i, job_id in enumerate(retrieved[name])} for name in ["lexical", "dense"]]
    eligible, excluded, verification = [], [], []
    for job in jobs:
        decisions, issues = constraints(job, prefs)
        job_tokens = set(tokens(job_text(job)))
        negative_matches = [item for item in context.exclusions if set(tokens(item.term)) <= job_tokens]
        for item in negative_matches:
            if item.constraint_type == "hard":
                issues.append(f"conflict:search_context:excluded_term:{item.term}")
        if mode != "lexical" and issues:
            item = {"job": job, "reasons": issues}
            (
                verification
                if any(x.startswith("unknown") for x in issues)
                and not any(x.startswith("conflict") or x == "expired" for x in issues)
                else excluded
            ).append(item)
            continue
        shared = sorted(
            {
                s
                for s in job["required_skills"]
                if any(vocabulary.equivalent_overlap(s, p) for p in profile["skills"])
            }
        )
        missing = sorted(set(job["required_skills"]) - set(shared))
        skill = len(shared) / max(1, len(job["required_skills"]))
        intent_prefs = [
            p
            for p in prefs
            if p["category"] in ["preferred_roles", "responsibilities", "aspirations", "technical_interests"]
        ]
        intent = sum(any(v in job_text(job).lower() for v in p["value"]) for p in intent_prefs) / max(
            1, len(intent_prefs)
        )
        memory_hits = [
            term
            for term in profile.get("_intent_sources", {})
            if negative_hit(term, job_text(job), "keyword")
        ]
        if memory_hits:
            intent = min(1, intent + config["career_context_intent_bonus"])
        soft = [p for p in prefs if p["constraint_type"] == "soft"]
        compatible = []
        for p in soft:
            if p["category"] in ["company_stage", "employment_type", "industry", "work_authorization"]:
                satisfied = job.get(p["category"]) in p["value"]
            elif p["category"] == "work_location":
                satisfied = job.get("work_mode") in p["value"] or job.get("location") in p["value"]
            else:
                satisfied = any(v in job_text(job).lower() for v in p["value"])
            compatible.append(bool(satisfied))
        preference = sum(compatible) / len(compatible) if compatible else 1
        age = max(0, (clock.date() - datetime.fromisoformat(job["posted_date"]).date()).days)
        dimensions = {
            "skill_relevance": round(skill, 4),
            "career_intent": round(intent, 4),
            "experience_alignment": 1 if job["seniority"] == profile["seniority"] else 0.5,
            "preference_compatibility": round(preference, 4),
            "job_freshness": round(max(0, 1 - age / 60), 4),
        }
        rrf = sum(1 / (config["rrf_k"] + index.get(job["id"], len(jobs) + 1)) for index in indexes) / (
            2 / (config["rrf_k"] + 1)
        )
        score = (
            1 / indexes[0].get(job["id"], len(jobs) + 1)
            if mode == "lexical"
            else rrf
            if mode == "hybrid"
            else (1 - config["rrf_weight"]) * sum(dimensions[k] * w for k, w in config["weights"].items())
            + config["rrf_weight"] * rrf
        )
        if mode == "proposed" and implicit and job.get("focus") == "frontend":
            score -= min(0.03, implicit)
        soft_negatives = [item.term for item in negative_matches if item.constraint_type == "soft"]
        deduction = (
            0
            if mode != "proposed"
            else min(
                config["negative_term_penalty_cap"], len(soft_negatives) * config["negative_term_penalty"]
            )
        )
        negative_references = sorted(
            {
                f"job:{job['id']}:{field}"
                for field, text in {
                    "title": job["title"],
                    "description": job["description"],
                    "required_skills": " ".join(job["required_skills"]),
                    "focus": job.get("focus", ""),
                }.items()
                if any(set(tokens(term)) & set(tokens(text)) for term in soft_negatives)
            }
        )
        if mode != "lexical":
            score = max(0, score - deduction)
        durable_avoidances = [
            item
            for item in profile.get("_memory_items", [])
            if item["kind"] == "avoidance"
            and item["constraint_type"] == "soft"
            and any(
                negative_hit(term, job_text(job), item.get("target", "keyword")) for term in item["terms"]
            )
        ]
        durable_penalty = (
            min(
                config["durable_avoidance_penalty_cap"],
                config["durable_avoidance_penalty"] * len(durable_avoidances),
            )
            if mode == "proposed"
            else 0
        )
        score = max(0, score - durable_penalty)
        uncertainties = [
            f"{label} is not published."
            for key, label in [
                ("salary_min", "Salary"),
                ("work_authorization", "Work authorization"),
                ("location", "Location"),
                ("work_mode", "Work mode"),
            ]
            if job.get(key) is None
        ]
        evidence = [
            {
                "reference": f"profile:skills:{source_skill}",
                "job_reference": f"job:{job['id']}:required_skills",
                "claim": f"Shared skill: {s}",
            }
            for s in shared
            for source_skill in profile.get("_base_skills", profile["skills"])
            if vocabulary.equivalent_overlap(source_skill, s)
        ]
        evidence += [
            {
                "reference": f"preference:{p.get('id', p['category'])}",
                "job_reference": f"job:{job['id']}:description",
                "claim": f"Stated interest overlaps: {v}",
            }
            for p in intent_prefs
            for v in p["value"]
            if v in job_text(job).lower()
        ]
        memory_evidence = [
            {
                "reference": f"memory:{source['id']}",
                "job_reference": f"job:{job['id']}:required_skills",
                "claim": f"Self-reported experience: {term}",
                "source_text": source["source_text"],
            }
            for term, sources in profile.get("_skill_sources", {}).items()
            if any(vocabulary.equivalent_overlap(term, s) for s in shared)
            for source in sources[:1]
        ]
        memory_evidence += [
            {
                "reference": f"memory:{source['id']}",
                "job_reference": f"job:{job['id']}:description",
                "claim": f"Related career context: {term} (not a qualification claim)",
                "source_text": source["source_text"],
            }
            for term in memory_hits
            for source in profile["_intent_sources"][term][:1]
        ]
        eligible.append(
            {
                "job": job,
                "score": round(score * 100, 2),
                "dimensions": dimensions,
                "explanation": {
                    "summary": f"{len(shared)} of {len(job['required_skills'])} required skills overlap your synthetic profile.",
                    "evidence": evidence,
                    "constraint_evidence": decisions,
                    "missing_qualifications": missing,
                    "uncertainties": uncertainties,
                    "method": "deterministic_grounded",
                    "score_label": "Heuristic compatibility; not hiring probability",
                    "memory_evidence": memory_evidence[:10],
                    "memory_adjustments": {
                        "avoidance_ids": [item["id"] for item in durable_avoidances],
                        "deduction_points": round(durable_penalty * 100, 2),
                    },
                    "search_context_adjustments": {
                        "scope": "this_search_only",
                        "matched_negative_terms": soft_negatives,
                        "deduction_points": round(deduction * 100, 2),
                        "job_references": negative_references,
                        "method": "explicit lexical terms; no inferred lasting preference",
                    },
                },
            }
        )
    eligible.sort(key=lambda item: (-item["score"], item["job"]["id"]))
    for i, item in enumerate(eligible):
        item["rank"] = i + 1
    return {
        "results": eligible,
        "excluded": excluded,
        "needs_verification": verification,
        "eligible_count": len(eligible),
        "retrieval_backend": retrieved["backend"],
        "ranking_ms": round((perf_counter() - started) * 1000, 2),
    }


def inputs(session: Session, user_id: str, query: str):
    jobs = [j.data for j in session.scalars(select(Job).order_by(Job.id))]
    profile = career_memory.profile_context(
        session.get(Profile, user_id).data, career_memory.active(session, user_id)
    )
    retrieved = native_retrieval(session, query, jobs)
    retrieved["embedding_hash"] = fingerprint(
        [
            (row.job_id, row.model_id, [float(value) for value in row.embedding])
            for row in session.scalars(select(JobEmbedding).order_by(JobEmbedding.job_id))
        ]
    )
    return jobs, profile, retrieved


def search(
    session: Session, user_id: str, query: str, limit: int = 30, context: SearchContext | None = None
) -> dict:
    started = perf_counter()
    jobs, profile, retrieved = inputs(session, user_id, query)
    retrieval_ms = (perf_counter() - started) * 1000
    prefs = memory.active(session, user_id)
    context = context or SearchContext()
    result = rank(
        jobs,
        [*prefs, *career_memory.constraints(profile["_memory_items"])],
        profile,
        query,
        retrieved,
        search_context=context,
    )
    run = MatchRun(
        user_id=user_id,
        kind="search",
        revision=memory.revision(session, user_id),
        metadata_json={
            "config": CONFIG,
            "corpus_hash": fingerprint(jobs),
            "preferences": prefs,
            "career_items": profile["_memory_items"],
            "catalog_hash": vocabulary.identity(),
            "profile": profile,
            "query": query,
            "retrieval_ms": round(retrieval_ms, 2),
            "search_context": context.model_dump(mode="json"),
        },
    )
    session.add(run)
    session.flush()
    for item in result["results"][:limit]:
        record = MatchResult(run_id=run.id, job_id=item["job"]["id"], rank=item["rank"], score=item["score"])
        session.add(record)
        session.flush()
        session.add(MatchExplanation(id=record.id, data=item["explanation"]))
        item["match_result_id"] = record.id
    return {
        **result,
        "results": result["results"][:limit],
        "run_id": run.id,
        "revision": run.revision,
        "config": CONFIG,
        "retrieval_ms": round(retrieval_ms, 2),
        "search_context": context.model_dump(mode="json"),
        "context_scope": "this_search_only",
        "corpus_size": len(jobs),
    }


def preview(session: Session, user_id: str, request: PreviewInput) -> dict:
    if memory.revision(session, user_id) != request.expected_revision:
        raise DomainError(409, "memory_conflict", "Refresh career memory before previewing.")
    jobs, profile, retrieved = inputs(session, user_id, request.query)
    current = memory.active(session, user_id)
    proposed = memory.resolve(current, request.changes)
    current_items = career_memory.active(session, user_id)
    proposed_items = career_memory.resolve(session, user_id, current_items, request.item_operations)
    if request.suggestion_id:
        suggestion = owned(session, Suggestion, request.suggestion_id, user_id)
        if suggestion.status != "pending":
            raise DomainError(409, "suggestion_closed", "This suggestion is no longer pending.")
        if any(p.constraint_type == "hard" for p in request.changes) or request.item_operations:
            raise DomainError(
                422, "feedback_soft_only", "Feedback suggestions may only create soft preferences."
            )
    stamp = now()
    before = rank(
        jobs,
        [*current, *career_memory.constraints(current_items)],
        profile,
        request.query,
        retrieved,
        clock=stamp,
    )
    base_profile = session.get(Profile, user_id).data
    after = rank(
        jobs,
        [*proposed, *career_memory.constraints(proposed_items)],
        career_memory.profile_context(base_profile, proposed_items),
        request.query,
        retrieved,
        clock=stamp,
    )
    old = {i["job"]["id"]: i for i in before["results"]}
    new = {i["job"]["id"]: i for i in after["results"]}
    changes = [
        {
            "job": new[k]["job"] if k in new else old[k]["job"],
            "before_rank": old[k]["rank"] if k in old else None,
            "after_rank": new[k]["rank"] if k in new else None,
            "before_score": old[k]["score"] if k in old else None,
            "after_score": new[k]["score"] if k in new else None,
            "kind": "newly_eligible"
            if k not in old
            else "excluded"
            if k not in new
            else "unchanged"
            if old[k]["rank"] == new[k]["rank"] and old[k]["score"] == new[k]["score"]
            else "reranked",
            "reason": "Constraint eligibility changed."
            if k not in old or k not in new
            else "Same retrieval inputs; changed preference compatibility and career-intent dimensions.",
        }
        for k in sorted(old.keys() | new.keys())
    ]
    summary = {
        kind: sum(c["kind"] == kind for c in changes)
        for kind in ["newly_eligible", "excluded", "reranked", "unchanged"]
    }
    data = {
        "request": request.model_dump(mode="json"),
        "corpus": jobs,
        "corpus_hash": fingerprint(jobs),
        "profile": profile,
        "profile_hash": fingerprint(profile),
        "retrieved": retrieved,
        "config": CONFIG,
        "current_preferences": current,
        "catalog_hash": vocabulary.identity(),
        "current_items": current_items,
        "proposed_items": proposed_items,
        "proposed_preferences": proposed,
        "before": before,
        "after": after,
        "changes": changes,
        "summary": summary,
        "clock": stamp.isoformat(),
    }
    run = MatchRun(user_id=user_id, kind="preview", revision=request.expected_revision, metadata_json=data)
    session.add(run)
    session.flush()
    return preview_view(run)


def preview_view(run: MatchRun) -> dict:
    data = run.metadata_json
    return {
        "id": run.id,
        "status": run.status,
        "revision": run.revision,
        "before": data["before"],
        "after": data["after"],
        "changes": data["changes"],
        "summary": data["summary"],
        "current_preferences": data["current_preferences"],
        "current_items": data["current_items"],
        "proposed_items": data["proposed_items"],
        "catalog_hash": data["catalog_hash"],
        "proposed_preferences": data["proposed_preferences"],
        "config": data["config"],
        "corpus_hash": data["corpus_hash"],
        "expires_at": (run.created_at + timedelta(seconds=settings().preview_ttl_seconds)).isoformat(),
    }


def commit(session: Session, user_id: str, preview_id: str) -> dict:
    run = owned(session, MatchRun, preview_id, user_id)
    if run.kind != "preview" or run.status != "ready":
        raise DomainError(409, "preview_closed", "This preview cannot be committed.")
    data = run.metadata_json
    if data.get("catalog_hash") != vocabulary.identity():
        raise DomainError(
            409, "stale_preview", "Vocabulary or memory format changed. Generate a fresh preview."
        )
    jobs, profile, retrieved = inputs(session, user_id, data["request"]["query"])
    if (
        run.created_at + timedelta(seconds=settings().preview_ttl_seconds) < now()
        or fingerprint(jobs) != data["corpus_hash"]
        or fingerprint(profile) != data["profile_hash"]
        or retrieved["embedding_hash"] != data["retrieved"]["embedding_hash"]
        or data["config"] != CONFIG
        or memory.active(session, user_id) != data["current_preferences"]
        or career_memory.active(session, user_id) != data.get("current_items", [])
        or any(
            p.get("valid_to") and naive(datetime.fromisoformat(p["valid_to"])) <= now()
            for p in data.get("proposed_items", [])
        )
    ):
        raise DomainError(
            409, "stale_preview", "Preview inputs changed or expired. Generate a fresh comparison."
        )
    preferences = memory.apply(
        session,
        user_id,
        [PreferenceInput.model_validate(p) for p in data["request"]["changes"]],
        run.revision,
    )
    career_memory.apply(
        session,
        user_id,
        [CareerItemInput.model_validate(item) for item in data["request"].get("item_operations", [])],
    )
    actual_items = career_memory.active(session, user_id)
    data = {
        **data,
        "after": rank(
            data["corpus"],
            [*preferences, *career_memory.constraints(actual_items)],
            career_memory.profile_context(session.get(Profile, user_id).data, actual_items),
            data["request"]["query"],
            data["retrieved"],
            clock=datetime.fromisoformat(data["clock"]),
        ),
    }
    run.metadata_json = data
    run.status = "committed"
    if data["request"].get("suggestion_id"):
        owned(session, Suggestion, data["request"]["suggestion_id"], user_id).status = "confirmed"
    return {
        "preferences": preferences,
        "revision": run.revision + 1,
        "matches": data["after"],
        "preview_id": run.id,
    }
