import json
import logging
import secrets
from collections import defaultdict, deque
from contextlib import asynccontextmanager
from datetime import datetime
from time import monotonic, perf_counter
from uuid import uuid4

from fastapi import Depends, FastAPI, Header, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError, OperationalError
from sqlalchemy.orm import Session

from app import (
    agents,
    applications,
    career_memory,
    conversations,
    evaluations,
    introductions,
    matching,
    memory,
    memory_search,
    resumes,
    vocabulary,
)
from app.config import settings
from app.db import SessionLocal, engine, owned, session_dependency
from app.errors import DomainError
from app.models import (
    Application,
    CareerItem,
    Conversation,
    EvaluationRun,
    FeedbackEvent,
    Job,
    MatchExplanation,
    MatchResult,
    MatchRun,
    Message,
    Preference,
    Profile,
    ResumeReview,
    Suggestion,
    User,
)
from app.schemas import (
    ApplicationInput,
    ApplicationPatch,
    ConfirmInput,
    ConversationTurnInput,
    DeliveryInput,
    DismissInput,
    FeedbackInput,
    FollowUpInput,
    IntroductionResponseInput,
    IntroductionVersionCommand,
    MeetingInput,
    MeetingOutcomeInput,
    MemoryChange,
    MessageInput,
    PreferenceInput,
    PreviewInput,
    RestoreInput,
    ResumeDecisionInput,
    ResumeReviewInput,
    RevisionInput,
    SearchInput,
    SettingsInput,
    TransitionInput,
)
from app.seed import seed

logger = logging.getLogger("elip")
logging.basicConfig(level=logging.INFO, format="%(message)s")
logging.getLogger("httpx").setLevel(logging.WARNING)


@asynccontextmanager
async def lifespan(_):
    if settings().demo_mode:
        with SessionLocal.begin() as session:
            seed(session)
    yield


app = FastAPI(
    title="Elip Intelligence Lab",
    version="0.1.0",
    lifespan=lifespan,
    description="Independent synthetic prototype. Deterministic demo extraction; never submits external applications.",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings().cors_origins.split(","),
    allow_credentials=False,
    allow_methods=["GET", "POST", "PATCH", "DELETE"],
    allow_headers=["Authorization", "Content-Type", "X-Request-ID"],
)
limits = defaultdict(deque)
diagnostics = deque(maxlen=200)


@app.middleware("http")
async def observe(request: Request, call_next):
    request_id = str(uuid4())
    request.state.request_id = request_id
    started = perf_counter()
    # Local process limiter. Shared distributed rate limiting belongs at the ingress for multi-worker deployment.
    key = request.client.host if request.client else "unknown"
    bucket, clock = limits[key], monotonic()
    while bucket and bucket[0] < clock - 60:
        bucket.popleft()
    if len(bucket) >= settings().rate_limit_per_minute:
        return JSONResponse(
            status_code=429,
            content={
                "error": {"code": "rate_limit", "message": "Too many requests. Try again in a minute."},
                "request_id": request_id,
            },
            headers={"Retry-After": "60", "X-Request-ID": request_id},
        )
    bucket.append(clock)
    response = await call_next(request)
    elapsed = round((perf_counter() - started) * 1000, 2)
    # Route template only; never log personal text, tokens, query strings or object IDs.
    record = {
        "request_id": request_id,
        "route": getattr(request.scope.get("route"), "path", "unmatched"),
        "method": request.method,
        "status": response.status_code,
        "duration_ms": elapsed,
    }
    diagnostics.append(record)
    logger.info(json.dumps(record))
    response.headers["X-Request-ID"] = request_id
    return response


@app.exception_handler(DomainError)
async def domain_error(request, exc):
    return JSONResponse(
        status_code=exc.status,
        content={
            "error": {
                "code": exc.code,
                "message": exc.message,
                "retryable": exc.retryable,
                "details": exc.details,
            },
            "request_id": request.state.request_id,
        },
    )


@app.exception_handler(RequestValidationError)
async def validation_error(request, _):
    return JSONResponse(
        status_code=422,
        content={
            "error": {
                "code": "invalid_input",
                "message": "Invalid request. Check required fields, dates, versions and value types.",
            },
            "request_id": request.state.request_id,
        },
    )


@app.exception_handler(IntegrityError)
async def integrity_error(request, _):
    return JSONResponse(
        status_code=409,
        content={
            "error": {
                "code": "integrity_conflict",
                "message": "A duplicate or concurrent update conflicted. Refresh and retry.",
            },
            "request_id": request.state.request_id,
        },
    )


@app.exception_handler(OperationalError)
async def operational_error(request, _):
    return JSONResponse(
        status_code=503,
        content={
            "error": {
                "code": "database_unavailable",
                "message": "Storage is temporarily unavailable. No update was confirmed.",
            },
            "request_id": request.state.request_id,
        },
    )


@app.exception_handler(Exception)
async def unexpected_error(request, _):
    request_id = getattr(request.state, "request_id", str(uuid4()))
    logger.error(json.dumps({"request_id": request_id, "event": "internal_error"}))
    return JSONResponse(
        status_code=500,
        content={
            "error": {
                "code": "internal_error",
                "message": "The operation failed. No update was confirmed. Retry or share the request ID with the maintainer.",
            },
            "request_id": request_id,
        },
        headers={"X-Request-ID": request_id},
    )


def tenant(
    authorization: str | None = Header(default=None),
    session: Session = Depends(session_dependency, scope="function"),
) -> str:
    if settings().demo_mode:
        seed(session)
        return "demo"
    supplied = (authorization or "").removeprefix("Bearer ")
    try:
        tokens = json.loads(settings().tenant_tokens or "{}")
    except json.JSONDecodeError as exc:
        raise DomainError(
            503, "auth_configuration", "Server authentication configuration is invalid."
        ) from exc
    for user_id, token in tokens.items():
        if supplied and secrets.compare_digest(supplied, token):
            if session.get(User, user_id) is None:
                raise DomainError(401, "unauthorized", "Tenant is not provisioned.")
            return user_id
    raise DomainError(401, "unauthorized", "A valid tenant bearer token is required.")


# Commit before sending success so an immediate refetch cannot read the old projection.
DB = Depends(session_dependency, scope="function")
TENANT = Depends(tenant, scope="function")
PREFIX = "/api/v1"


@app.get("/health")
def health():
    return {"status": "ok", "demo_mode": settings().demo_mode, "provider": settings().llm_provider}


@app.get(PREFIX + "/demo")
def demo(session: Session = DB, user_id: str = TENANT):
    user = session.get(User, user_id)
    return {
        "demo_mode": settings().demo_mode,
        "extraction_mode": settings().llm_provider,
        "revision": memory.revision(session, user_id),
        "profile": session.get(Profile, user_id).data,
        "implicit_ranking": user.implicit_ranking,
        "corpus_size": len(list(session.scalars(select(Job.id)))),
    }


@app.post(PREFIX + "/conversations/messages")
async def message(body: MessageInput, session: Session = DB, user_id: str = TENANT):
    started = perf_counter()
    if body.conversation_id:
        conversation = owned(session, Conversation, body.conversation_id, user_id)
    else:
        conversation = Conversation(user_id=user_id)
        session.add(conversation)
        session.flush()
    extraction = await agents.provider().extract(
        body.text, memory_search.context(session, user_id, body.text)
    )
    row = Message(
        conversation_id=conversation.id,
        user_id=user_id,
        text=body.text,
        extraction=extraction.model_dump(mode="json"),
    )
    session.add(row)
    session.flush()
    data = extraction.model_dump(mode="json")
    for proposed in [*data["preferences"], *data["items"]]:
        proposed["source_reference"] = f"message:{row.id}"
    row.extraction = data
    return {
        **data,
        "message_id": row.id,
        "conversation_id": conversation.id,
        "revision": memory.revision(session, user_id),
        "extraction_ms": round((perf_counter() - started) * 1000, 2),
        "llm_token_usage": extraction._token_usage or None,
        "persisted_preferences": False,
    }


@app.get(PREFIX + "/conversations")
def conversation_list(
    before: str | None = None,
    limit: int = Query(50, ge=1, le=100),
    session: Session = DB,
    user_id: str = TENANT,
):
    rows = conversations.recent(session, user_id, before, limit + 1)
    return {
        "conversations": rows[:limit],
        "next_cursor": rows[limit - 1]["id"] if len(rows) > limit else None,
    }


@app.post(PREFIX + "/conversations")
def conversation_create(session: Session = DB, user_id: str = TENANT):
    return conversations.create(session, user_id)


@app.get(PREFIX + "/conversations/{conversation_id}")
def conversation_detail(
    conversation_id: str,
    before: str | None = None,
    limit: int = Query(100, ge=1, le=200),
    session: Session = DB,
    user_id: str = TENANT,
):
    return conversations.detail(session, user_id, conversation_id, before, limit)


@app.get(PREFIX + "/memory/vocabulary")
def memory_vocabulary(
    q: str = Query("", max_length=150),
    kind: str | None = None,
    limit: int = Query(30, ge=1, le=500),
    user_id: str = TENANT,
):
    concepts = [{**c, "label": c.get("title", c["value"])} for c in vocabulary.catalog()["concepts"]]
    filtered = [
        c
        for c in concepts
        if (not kind or c["kind"] == kind)
        and (not q or any(q.lower() in term.lower() for term in [c["label"], c["value"], *c["aliases"]]))
    ]
    return {
        "concepts": filtered[:limit],
        "total": len(filtered),
        "catalog_size": len(concepts),
        "catalog_hash": vocabulary.identity(),
        "method": "Curated equivalences; related technologies do not prove qualifications.",
    }


@app.get(PREFIX + "/memory/search")
def memory_lookup(
    q: str = Query(..., min_length=1, max_length=500),
    scope: str = Query("current", pattern="^(current|history|conversations|all)$"),
    limit: int = Query(10, ge=1, le=50),
    session: Session = DB,
    user_id: str = TENANT,
):
    return memory_search.search(session, user_id, q, scope, limit)


@app.post(PREFIX + "/memory/reindex")
def memory_reindex(session: Session = DB, user_id: str = TENANT):
    return memory_search.rebuild(session, user_id, force=True)


@app.get(PREFIX + "/memory/items")
def memory_items(
    valid_at: datetime | None = None,
    known_at: datetime | None = None,
    session: Session = DB,
    user_id: str = TENANT,
):
    return {
        "items": career_memory.active(session, user_id, valid_at, known_at),
        "revision": memory.revision(session, user_id),
    }


@app.get(PREFIX + "/memory/items/{item_id}/history")
def item_history(item_id: str, session: Session = DB, user_id: str = TENANT):
    return {"history": career_memory.history(session, user_id, item_id)}


@app.delete(PREFIX + "/memory/items/{item_id}")
def item_delete(
    item_id: str, expected_revision: int = Query(..., ge=0), session: Session = DB, user_id: str = TENANT
):
    career_memory.remove(session, user_id, item_id, expected_revision)
    return {"deleted": True, "copied_snapshots_redacted": True}


@app.post(PREFIX + "/conversations/{conversation_id}/turns")
async def conversation_turn(
    conversation_id: str, body: ConversationTurnInput, session: Session = DB, user_id: str = TENANT
):
    return await conversations.turn(session, user_id, conversation_id, body)


@app.post(PREFIX + "/conversations/{conversation_id}/messages/{message_id}/preview")
def conversation_preview(conversation_id: str, message_id: str, session: Session = DB, user_id: str = TENANT):
    return conversations.preview_draft(session, user_id, conversation_id, message_id)


@app.get(PREFIX + "/resume/reviews")
def resume_list(session: Session = DB, user_id: str = TENANT):
    return {"reviews": resumes.recent(session, user_id)}


@app.post(PREFIX + "/resume/reviews")
def resume_create(body: ResumeReviewInput, session: Session = DB, user_id: str = TENANT):
    return resumes.create(session, user_id, body.job_id)


@app.get(PREFIX + "/resume/reviews/{review_id}")
def resume_detail(review_id: str, session: Session = DB, user_id: str = TENANT):
    return resumes.detail(session, user_id, review_id)


@app.patch(PREFIX + "/resume/reviews/{review_id}/decision")
def resume_decision(review_id: str, body: ResumeDecisionInput, session: Session = DB, user_id: str = TENANT):
    return resumes.decide(session, user_id, review_id, body)


@app.get(PREFIX + "/resume/reviews/{review_id}/export")
def resume_export(review_id: str, session: Session = DB, user_id: str = TENANT):
    return resumes.export(session, user_id, review_id)


@app.get(PREFIX + "/preferences")
def preferences(
    valid_at: datetime | None = None,
    known_at: datetime | None = None,
    session: Session = DB,
    user_id: str = TENANT,
):
    return {
        "preferences": memory.active(session, user_id, valid_at, known_at),
        "revision": memory.revision(session, user_id),
    }


@app.post(PREFIX + "/preferences")
def create_preferences(body: MemoryChange, session: Session = DB, user_id: str = TENANT):
    return {
        "preferences": memory.apply(session, user_id, body.changes, body.expected_revision),
        "revision": body.expected_revision + 1,
    }


@app.patch(PREFIX + "/preferences/{preference_id}")
def update_preference(preference_id: str, body: MemoryChange, session: Session = DB, user_id: str = TENANT):
    pref = owned(session, Preference, preference_id, user_id)
    if len(body.changes) != 1 or body.changes[0].category != pref.category:
        raise DomainError(422, "category_mismatch", "Edit the existing preference category only.")
    return create_preferences(body, session, user_id)


@app.delete(PREFIX + "/preferences/{preference_id}")
def delete_preference(
    preference_id: str, expected_revision: int, session: Session = DB, user_id: str = TENANT
):
    memory.remove(session, user_id, preference_id, expected_revision)
    return {"deleted": True, "revision": expected_revision + 1, "derived_snapshots_redacted": True}


@app.get(PREFIX + "/preferences/{preference_id}/history")
def preference_history(preference_id: str, session: Session = DB, user_id: str = TENANT):
    return {"history": memory.history(session, user_id, preference_id)}


@app.post(PREFIX + "/preferences/{preference_id}/restore")
def restore(preference_id: str, body: RestoreInput, session: Session = DB, user_id: str = TENANT):
    versions = memory.history(session, user_id, preference_id)
    old = next((v for v in versions if v["version_id"] == body.version_id), None)
    if old is None:
        raise DomainError(404, "not_found", "Historical version not found.")
    current = next((p for p in memory.active(session, user_id) if p["id"] == preference_id), None)
    values = old["value"] or (
        current["value"] if current else next(v["value"] for v in versions if v["value"])
    )
    change = PreferenceInput(
        **{k: old[k] for k in ["category", "constraint_type", "confidence"]},
        value=values,
        operation="replace" if old["value"] else "remove",
        source_type="user_confirmed",
        source_text=f"Restored version {old['version']} by user",
        source_reference=old["version_id"],
    )
    return matching.preview(
        session, user_id, PreviewInput(changes=[change], expected_revision=body.expected_revision)
    )


@app.get(PREFIX + "/jobs")
def jobs(q: str = "", session: Session = DB, user_id: str = TENANT):
    statement = select(Job).order_by(Job.id)
    if q:
        statement = statement.where(Job.title.ilike("%" + q[:150] + "%"))
    return {"jobs": [j.data for j in session.scalars(statement.limit(240))]}


@app.post(PREFIX + "/matches/search")
def search(body: SearchInput, session: Session = DB, user_id: str = TENANT):
    return matching.search(session, user_id, body.query, body.limit, body.context)


@app.post(PREFIX + "/matches/preview")
def preview(body: PreviewInput, session: Session = DB, user_id: str = TENANT):
    return matching.preview(session, user_id, body)


@app.post(PREFIX + "/matches/preview/{preview_id}/commit")
def commit(preview_id: str, session: Session = DB, user_id: str = TENANT):
    return matching.commit(session, user_id, preview_id)


@app.delete(PREFIX + "/matches/preview/{preview_id}")
def cancel(preview_id: str, session: Session = DB, user_id: str = TENANT):
    run = owned(session, MatchRun, preview_id, user_id)
    if run.kind != "preview" or run.status != "ready":
        raise DomainError(409, "preview_closed", "Preview is no longer open.")
    run.status = "cancelled"
    return {"cancelled": True}


@app.get(PREFIX + "/matches/{result_id}/explanation")
def explanation(result_id: str, session: Session = DB, user_id: str = TENANT):
    result = session.get(MatchResult, result_id)
    if result is None:
        raise DomainError(404, "not_found", "Recommendation not found.")
    owned(session, MatchRun, result.run_id, user_id)
    row = session.get(MatchExplanation, result.id)
    return {"explanation": row.data if row else {"privacy_redacted": True}}


@app.get(PREFIX + "/applications")
def list_applications(session: Session = DB, user_id: str = TENANT):
    return {
        "applications": [
            applications.view(a)
            for a in session.scalars(
                select(Application)
                .where(Application.user_id == user_id)
                .order_by(Application.created_at.desc())
            )
        ]
    }


@app.post(PREFIX + "/applications")
def create_application(body: ApplicationInput, session: Session = DB, user_id: str = TENANT):
    return applications.create(session, user_id, body)


@app.get(PREFIX + "/applications/{application_id}")
def application_detail(application_id: str, session: Session = DB, user_id: str = TENANT):
    return applications.detail(session, user_id, application_id)


@app.patch(PREFIX + "/applications/{application_id}")
def application_patch(
    application_id: str, body: ApplicationPatch, session: Session = DB, user_id: str = TENANT
):
    return applications.patch(session, user_id, application_id, body)


@app.post(PREFIX + "/applications/{application_id}/transition")
def application_transition(
    application_id: str, body: TransitionInput, session: Session = DB, user_id: str = TENANT
):
    return applications.transition(session, user_id, application_id, body)


@app.get(PREFIX + "/applications/{application_id}/events")
def application_events(application_id: str, session: Session = DB, user_id: str = TENANT):
    return {"events": applications.detail(session, user_id, application_id)["events"]}


@app.post(PREFIX + "/feedback")
def feedback(body: FeedbackInput, session: Session = DB, user_id: str = TENANT):
    return applications.feedback(session, user_id, body)


@app.get(PREFIX + "/feedback/suggestions")
def suggestions(session: Session = DB, user_id: str = TENANT):
    return {"suggestions": applications.suggestions(session, user_id)}


@app.post(PREFIX + "/feedback/suggestions/{suggestion_id}/confirm")
def confirm(suggestion_id: str, body: ConfirmInput, session: Session = DB, user_id: str = TENANT):
    owned(session, Suggestion, suggestion_id, user_id)
    run = owned(session, MatchRun, body.preview_id, user_id)
    if run.metadata_json.get("request", {}).get("suggestion_id") != suggestion_id:
        raise DomainError(422, "preview_mismatch", "Preview this suggestion before confirming it.")
    return matching.commit(session, user_id, body.preview_id)


@app.post(PREFIX + "/feedback/suggestions/{suggestion_id}/dismiss")
def dismiss(suggestion_id: str, body: DismissInput, session: Session = DB, user_id: str = TENANT):
    row = owned(session, Suggestion, suggestion_id, user_id)
    if row.status != "pending":
        raise DomainError(409, "suggestion_closed", "This suggestion was already resolved.")
    row.status = "suppressed" if body.do_not_suggest else "dismissed"
    return {"status": row.status}


@app.get(PREFIX + "/insights")
def insights(session: Session = DB, user_id: str = TENANT):
    return applications.insights(session, user_id)


@app.post(PREFIX + "/evaluations/run")
def evaluate(session: Session = DB, user_id: str = TENANT):
    return evaluations.run(session, user_id)


@app.get(PREFIX + "/evaluations")
def evaluation_list(session: Session = DB, user_id: str = TENANT):
    return {
        "runs": [
            {"id": r.id, "created_at": r.created_at.isoformat(), **r.data}
            for r in session.scalars(
                select(EvaluationRun)
                .where(EvaluationRun.user_id == user_id)
                .order_by(EvaluationRun.created_at.desc())
                .limit(10)
            )
        ]
    }


@app.get(PREFIX + "/evaluations/{run_id}")
def evaluation_detail(run_id: str, session: Session = DB, user_id: str = TENANT):
    row = owned(session, EvaluationRun, run_id, user_id)
    return {"id": row.id, **row.data}


@app.get(PREFIX + "/diagnostics")
def diagnostic_view(user_id: str = TENANT):
    return {
        "storage": engine.dialect.name,
        "provider": settings().llm_provider,
        "request_count_in_window": len(diagnostics),
        "events": list(diagnostics)[-30:],
        "scope": "Process-local redacted operational timings; reset on restart. No token usage is available in demo mode.",
    }


@app.patch(PREFIX + "/settings")
def update_settings(body: SettingsInput, session: Session = DB, user_id: str = TENANT):
    if body.implicit_ranking:
        raise DomainError(
            422,
            "feature_unavailable",
            "Implicit ranking is not enabled in this version. Confirm a feedback suggestion instead.",
        )
    session.get(User, user_id).implicit_ranking = body.implicit_ranking
    return {"implicit_ranking": False, "note": "This version uses confirmed preferences only."}


@app.get(PREFIX + "/data/export")
def export_data(session: Session = DB, user_id: str = TENANT):
    return {
        "match_runs": [
            {
                "id": row.id,
                "kind": row.kind,
                "status": row.status,
                "created_at": row.created_at.isoformat(),
                "metadata": row.metadata_json,
            }
            for row in session.scalars(select(MatchRun).where(MatchRun.user_id == user_id))
        ],
        "evaluation_runs": [
            {"id": row.id, "created_at": row.created_at.isoformat(), "data": row.data}
            for row in session.scalars(select(EvaluationRun).where(EvaluationRun.user_id == user_id))
        ],
        "profile": session.get(Profile, user_id).data,
        "career_items": [
            career_memory.history(session, user_id, item.id)
            for item in session.scalars(select(CareerItem).where(CareerItem.user_id == user_id))
        ],
        "preferences": [
            memory.history(session, user_id, p.id)
            for p in session.scalars(select(Preference).where(Preference.user_id == user_id))
        ],
        "conversations": [
            {
                "id": m.id,
                "conversation_id": m.conversation_id,
                "text": m.text,
                "extraction": m.extraction,
                "created_at": m.created_at.isoformat(),
            }
            for m in session.scalars(select(Message).where(Message.user_id == user_id))
        ],
        "applications": [
            applications.detail(session, user_id, a.id)
            for a in session.scalars(select(Application).where(Application.user_id == user_id))
        ],
        "introductions": introductions.export(session, user_id),
        "suggestions": applications.suggestions(session, user_id),
        "resume_reviews": [
            resumes.detail(session, user_id, row.id)
            for row in session.scalars(select(ResumeReview).where(ResumeReview.user_id == user_id))
        ],
        "feedback": [
            {"id": e.id, "actor": e.actor, "reason": e.reason, "application_id": e.application_id}
            for e in session.scalars(select(FeedbackEvent).where(FeedbackEvent.user_id == user_id))
        ],
    }


@app.delete(PREFIX + "/data")
def delete_data(body: RevisionInput, session: Session = DB, user_id: str = TENANT):
    memory.guard(session, user_id, body.expected_revision)
    session.delete(session.get(User, user_id))
    session.flush()
    return {
        "deleted": True,
        "note": "All tenant rows removed. In demo mode a fresh synthetic identity is provisioned on the next visit.",
    }


def require_demo():
    if not settings().demo_mode:
        raise DomainError(403, "demo_disabled", "Demo reset actions are disabled in non-demo mode.")


@app.post(PREFIX + "/demo/reset")
def reset(session: Session = DB, user_id: str = TENANT):
    require_demo()
    session.execute(delete(User).where(User.id == user_id))
    session.flush()
    session.expire_all()
    seed(session, user_id)
    return {"reset": True, "revision": 0}


@app.post(PREFIX + "/demo/canonical")
def canonical(session: Session = DB, user_id: str = TENANT):
    reset(session, user_id)
    memory.apply(session, user_id, agents.extract_demo(agents.CANONICAL).preferences, 0)
    match = matching.search(session, user_id, "Applied AI agent infrastructure python", 30)
    saved = []
    for job_id, stage in [
        ("syn-030", "interviewing"),
        ("syn-060", "applied"),
        ("syn-002", "preparing"),
        ("syn-032", "saved"),
    ]:
        app_data = applications.create(session, user_id, ApplicationInput(job_id=job_id))
        route = ["preparing", "applied", "interviewing"]
        for target in route[: route.index(stage) + 1] if stage in route else []:
            app_data = applications.transition(
                session,
                user_id,
                app_data["id"],
                TransitionInput(
                    new_status=target, expected_version=app_data["version"], idempotency_key=str(uuid4())
                ),
            )
        saved.append(app_data["id"])
        if stage == "interviewing":
            from datetime import UTC, timedelta

            from app.db import now

            introductions.record_meeting(
                session,
                user_id,
                app_data["id"],
                MeetingInput(
                    starts_at=(now() - timedelta(days=1)).replace(tzinfo=UTC),
                    expected_application_version=app_data["version"],
                    idempotency_key=str(uuid4()),
                ),
                source="synthetic_demo",
            )
    for job_id in ["syn-001", "syn-031", "syn-061"]:
        app_data = applications.create(session, user_id, ApplicationInput(job_id=job_id))
        applications.transition(
            session,
            user_id,
            app_data["id"],
            TransitionInput(
                new_status="rejected",
                expected_version=1,
                idempotency_key=str(uuid4()),
                reason="too_much_frontend",
                actor="candidate",
            ),
        )
    return {
        "loaded": True,
        "synthetic": True,
        "revision": 1,
        "saved_application_ids": saved,
        "eligible_count": match["eligible_count"],
        "next_step": "Preview remote or Bengaluru, then inspect the feedback suggestion.",
    }


@app.get(PREFIX + "/applications/{application_id}/follow-ups")
def follow_up_list(
    application_id: str,
    before: str | None = None,
    limit: int = Query(50, ge=1, le=100),
    session: Session = DB,
    user_id: str = TENANT,
):
    return introductions.collection(session, user_id, application_id, before, limit)


@app.post(PREFIX + "/applications/{application_id}/meetings")
def meeting_create(application_id: str, body: MeetingInput, session: Session = DB, user_id: str = TENANT):
    return introductions.record_meeting(session, user_id, application_id, body)


@app.patch(PREFIX + "/applications/{application_id}/meetings/{meeting_id}")
def meeting_update(
    application_id: str,
    meeting_id: str,
    body: MeetingOutcomeInput,
    session: Session = DB,
    user_id: str = TENANT,
):
    return introductions.meeting_outcome(session, user_id, application_id, meeting_id, body)


@app.post(PREFIX + "/applications/{application_id}/follow-up-requests")
def follow_up_create(application_id: str, body: FollowUpInput, session: Session = DB, user_id: str = TENANT):
    return introductions.create(session, user_id, application_id, body)


@app.get(PREFIX + "/applications/{application_id}/follow-up-requests/by-key/{operation_key}")
def follow_up_lookup(application_id: str, operation_key: str, session: Session = DB, user_id: str = TENANT):
    return introductions.by_key(session, user_id, application_id, operation_key)


@app.get(PREFIX + "/follow-up-requests/{request_id}")
def follow_up_detail(request_id: str, session: Session = DB, user_id: str = TENANT):
    return introductions.detail(session, user_id, request_id)


@app.post(PREFIX + "/follow-up-requests/{request_id}/cancel")
def follow_up_cancel(
    request_id: str, body: IntroductionVersionCommand, session: Session = DB, user_id: str = TENANT
):
    return introductions.cancel(session, user_id, request_id, body)


@app.get(PREFIX + "/demo/follow-up-inbox")
def follow_up_inbox(session: Session = DB, user_id: str = TENANT):
    return introductions.inbox(session, user_id)


@app.post(PREFIX + "/demo/follow-up-requests/{request_id}/delivery")
def follow_up_delivery(request_id: str, body: DeliveryInput, session: Session = DB, user_id: str = TENANT):
    return introductions.deliver(session, user_id, request_id, body)


@app.post(PREFIX + "/demo/follow-up-requests/{request_id}/respond")
def follow_up_response(
    request_id: str, body: IntroductionResponseInput, session: Session = DB, user_id: str = TENANT
):
    return introductions.respond(session, user_id, request_id, body)
