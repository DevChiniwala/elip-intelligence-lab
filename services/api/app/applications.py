from collections import Counter
from datetime import datetime

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app import career_memory, matching, memory
from app.db import owned, uid
from app.errors import DomainError
from app.models import (
    Application,
    ApplicationEvent,
    ApplicationNote,
    FeedbackEvent,
    Job,
    MatchExplanation,
    MatchResult,
    MatchRun,
    Profile,
    Suggestion,
)
from app.schemas import ApplicationInput, ApplicationPatch, FeedbackInput, TransitionInput

STAGES = ["saved", "preparing", "applied", "interviewing", "offer", "accepted", "rejected", "withdrawn"]
TRANSITIONS = {
    "saved": {"preparing", "applied", "rejected", "withdrawn"},
    "preparing": {"applied", "rejected", "withdrawn"},
    "applied": {"interviewing", "rejected", "withdrawn"},
    "interviewing": {"offer", "rejected", "withdrawn"},
    "offer": {"accepted", "rejected", "withdrawn"},
    "accepted": set(),
    "rejected": set(),
    "withdrawn": set(),
}


def event_dict(event: ApplicationEvent) -> dict:
    return {
        "id": event.id,
        "event_type": event.event_type,
        "previous_status": event.previous_status,
        "new_status": event.new_status,
        "source": event.source,
        "reason": event.reason,
        "version": event.version,
        "idempotency_key": event.idempotency_key,
        "created_at": event.created_at.isoformat(),
    }


def view(app: Application) -> dict:
    return {
        "id": app.id,
        "job_id": app.job_id,
        "job": app.job_snapshot,
        "original_match": app.original_match,
        "status": app.status,
        "version": app.version,
        "details": app.details,
        "archived": app.archived,
        "created_at": app.created_at.isoformat(),
    }


def create(session: Session, user_id: str, request: ApplicationInput) -> dict:
    original = {}
    if request.job_id:
        job = session.get(Job, request.job_id)
        if job is None:
            raise DomainError(404, "not_found", "Job not found.")
        if session.scalar(
            select(Application).where(Application.user_id == user_id, Application.job_id == job.id)
        ):
            raise DomainError(409, "duplicate_application", "This opportunity is already in your tracker.")
        snapshot = job.data
        if request.match_result_id:
            match = session.get(MatchResult, request.match_result_id)
            if match is None:
                raise DomainError(404, "not_found", "Recommendation not found.")
            run = owned(session, MatchRun, match.run_id, user_id)
            if match.job_id != job.id or run.status == "redacted":
                raise DomainError(
                    422, "match_mismatch", "Recommendation does not refer to this job or was removed."
                )
            explanation = session.get(MatchExplanation, match.id)
            original = {
                "run_id": run.id,
                "score": match.score,
                "explanation": explanation.data if explanation else {},
                "preferences": run.metadata_json["preferences"],
                "career_items": run.metadata_json.get("career_items", []),
                "revision": run.revision,
                "search_context": run.metadata_json.get("search_context", {}),
            }
        else:
            prefs = memory.active(session, user_id)
            items = career_memory.active(session, user_id)
            assessment = matching.rank(
                [snapshot],
                [*prefs, *career_memory.constraints(items)],
                career_memory.profile_context(session.get(Profile, user_id).data, items),
                "Applied AI",
            )
            original = {
                "revision": memory.revision(session, user_id),
                "preferences": prefs,
                "career_items": items,
                "assessment": assessment,
            }
    else:
        snapshot = {
            "id": None,
            "title": request.title,
            "company": request.company,
            "description": request.description,
            "synthetic": False,
            "manual": True,
            "source": {"type": "user_entered"},
        }
    app = Application(user_id=user_id, job_id=request.job_id, job_snapshot=snapshot, original_match=original)
    session.add(app)
    session.flush()
    session.add(
        ApplicationEvent(
            application_id=app.id,
            user_id=user_id,
            event_type="created",
            previous_status=None,
            new_status="saved",
            version=1,
            idempotency_key=uid(),
        )
    )
    session.flush()
    return view(app)


def transition(session: Session, user_id: str, application_id: str, request: TransitionInput) -> dict:
    app = owned(session, Application, application_id, user_id)
    existing = session.scalar(
        select(ApplicationEvent).where(
            ApplicationEvent.user_id == user_id, ApplicationEvent.idempotency_key == request.idempotency_key
        )
    )
    if existing:
        if (
            existing.application_id != app.id
            or existing.new_status != request.new_status
            or existing.reason != request.reason
        ):
            raise DomainError(
                409, "idempotency_conflict", "This operation key was used for a different transition."
            )
        return {**view(app), "event": event_dict(existing), "replayed": True}
    if request.new_status == app.status:
        raise DomainError(409, "duplicate_transition", "The application is already in this stage.")
    if not request.correction and request.new_status not in TRANSITIONS[app.status]:
        raise DomainError(
            422,
            "invalid_transition",
            "This stage change is invalid. Use an explicit correction to reopen or undo.",
        )
    if request.correction and not request.reason:
        raise DomainError(422, "correction_reason", "A correction requires a reason for the audit history.")
    previous = app.status
    changed = session.execute(
        update(Application)
        .where(
            Application.id == app.id,
            Application.user_id == user_id,
            Application.version == request.expected_version,
        )
        .values(status=request.new_status, version=request.expected_version + 1)
        .execution_options(synchronize_session=False)
    ).rowcount
    if not changed:
        raise DomainError(409, "application_conflict", "The application changed. Refresh before updating it.")
    event = ApplicationEvent(
        application_id=app.id,
        user_id=user_id,
        event_type="correction" if request.correction else "status_changed",
        previous_status=previous,
        new_status=request.new_status,
        source=request.actor,
        reason=request.reason,
        version=request.expected_version + 1,
        idempotency_key=request.idempotency_key,
    )
    session.add(event)
    session.flush()
    session.refresh(app)
    if request.new_status in ["rejected", "withdrawn"] and request.reason:
        allowed = FeedbackInput.model_fields["reason"].annotation.__args__
        reason = request.reason if request.reason in allowed else "other"
        feedback(session, user_id, FeedbackInput(application_id=app.id, actor=request.actor, reason=reason))
    return {**view(app), "event": event_dict(event), "replayed": False}


def patch(session: Session, user_id: str, app_id: str, request: ApplicationPatch) -> dict:
    app = owned(session, Application, app_id, user_id)
    details = {
        **app.details,
        **request.model_dump(
            exclude_unset=True, exclude={"expected_version", "note", "note_kind", "archived"}
        ),
    }
    for key in ["follow_up", "deadline"]:
        if details.get(key):
            try:
                datetime.fromisoformat(details[key])
            except ValueError as exc:
                raise DomainError(422, "invalid_date", "Dates must use ISO 8601 format.") from exc
    changed = session.execute(
        update(Application)
        .where(Application.id == app.id, Application.version == request.expected_version)
        .values(
            details=details,
            version=request.expected_version + 1,
            archived=app.archived if request.archived is None else request.archived,
        )
        .execution_options(synchronize_session=False)
    ).rowcount
    if not changed:
        raise DomainError(409, "application_conflict", "The application changed. Refresh before editing.")
    if request.note:
        session.add(
            ApplicationNote(application_id=app.id, user_id=user_id, text=request.note, kind=request.note_kind)
        )
    session.add(
        ApplicationEvent(
            application_id=app.id,
            user_id=user_id,
            event_type="details_updated",
            previous_status=app.status,
            new_status=app.status,
            source="user",
            version=request.expected_version + 1,
            idempotency_key=uid(),
        )
    )
    session.flush()
    session.refresh(app)
    return view(app)


def detail(session: Session, user_id: str, app_id: str) -> dict:
    app = owned(session, Application, app_id, user_id)
    result = view(app)
    result["events"] = [
        event_dict(e)
        for e in session.scalars(
            select(ApplicationEvent)
            .where(ApplicationEvent.application_id == app.id)
            .order_by(ApplicationEvent.version.desc())
        )
    ]
    result["notes"] = [
        {"id": n.id, "text": n.text, "kind": n.kind, "created_at": n.created_at.isoformat()}
        for n in session.scalars(
            select(ApplicationNote)
            .where(ApplicationNote.application_id == app.id)
            .order_by(ApplicationNote.created_at.desc())
        )
    ]
    if app.job_id:
        items = career_memory.active(session, user_id)
        result["current_assessment"] = matching.rank(
            [app.job_snapshot],
            [*memory.active(session, user_id), *career_memory.constraints(items)],
            career_memory.profile_context(session.get(Profile, user_id).data, items),
            "Applied AI",
        )
    else:
        result["current_assessment"] = {
            "message": "Manual job details are not normalized enough for a reliable compatibility score."
        }
    return result


def feedback(session: Session, user_id: str, request: FeedbackInput) -> dict:
    owned(session, Application, request.application_id, user_id)
    existing = session.scalar(
        select(FeedbackEvent).where(
            FeedbackEvent.user_id == user_id,
            FeedbackEvent.application_id == request.application_id,
            FeedbackEvent.reason == request.reason,
        )
    )
    if existing:
        return {"id": existing.id, "duplicate": True}
    event = FeedbackEvent(user_id=user_id, **request.model_dump())
    session.add(event)
    session.flush()
    # One event per distinct opportunity, candidate reasons only. A single signal never becomes memory.
    signals = list(
        session.scalars(
            select(FeedbackEvent).where(
                FeedbackEvent.user_id == user_id,
                FeedbackEvent.actor == "candidate",
                FeedbackEvent.reason == "too_much_frontend",
            )
        )
    )
    previous_suggestions = list(
        session.scalars(
            select(Suggestion).where(Suggestion.user_id == user_id, Suggestion.pattern == "frontend_focus")
        )
    )
    blocked = any(
        s.status in {"pending", "confirmed", "suppressed", "redacted"} for s in previous_suggestions
    )
    used_evidence = {event_id for s in previous_suggestions for event_id in s.evidence_ids}
    fresh_signals = [event for event in signals if event.id not in used_evidence]
    if len({e.application_id for e in fresh_signals}) >= 3 and not blocked:
        session.add(
            Suggestion(
                user_id=user_id,
                pattern="frontend_focus",
                evidence_ids=[e.id for e in fresh_signals],
                proposal={
                    "category": "responsibilities",
                    "value": ["ai infrastructure", "backend"],
                    "constraint_type": "soft",
                    "confidence": 1,
                    "source_type": "user_confirmed",
                    "source_text": "Confirmed candidate feedback: prioritize AI infrastructure and backend responsibilities.",
                },
            )
        )
        session.flush()
    return {"id": event.id, "duplicate": False, "authoritative_memory_changed": False}


def suggestions(session: Session, user_id: str) -> list[dict]:
    items = []
    for row in session.scalars(
        select(Suggestion).where(Suggestion.user_id == user_id).order_by(Suggestion.created_at.desc())
    ):
        evidence = list(
            session.scalars(
                select(FeedbackEvent).where(
                    FeedbackEvent.user_id == user_id, FeedbackEvent.id.in_(row.evidence_ids)
                )
            )
        )
        items.append(
            {
                "id": row.id,
                "pattern": row.pattern,
                "status": row.status,
                "proposal": row.proposal,
                "evidence": [
                    {
                        "id": e.id,
                        "application_id": e.application_id,
                        "reason": e.reason,
                        "actor": e.actor,
                        "created_at": e.created_at.isoformat(),
                    }
                    for e in evidence
                ],
            }
        )
    return items


def insights(session: Session, user_id: str) -> dict:
    apps = list(session.scalars(select(Application).where(Application.user_id == user_id)))
    events = list(
        session.scalars(
            select(ApplicationEvent)
            .where(ApplicationEvent.user_id == user_id)
            .order_by(ApplicationEvent.created_at)
        )
    )
    applied = {
        e.application_id for e in events if e.new_status == "applied" and e.event_type == "status_changed"
    }
    interviewed = {
        e.application_id
        for e in events
        if e.new_status == "interviewing" and e.event_type == "status_changed"
    } & applied
    offers = {
        e.application_id for e in events if e.new_status == "offer" and e.event_type == "status_changed"
    } & applied
    delays = []
    for app_id in applied:
        timeline = [e for e in events if e.application_id == app_id and e.event_type == "status_changed"]
        start = next(e.created_at for e in timeline if e.new_status == "applied")
        response = next(
            (
                e.created_at
                for e in timeline
                if e.created_at >= start
                and e.new_status in ["interviewing", "offer", "rejected"]
                and (e.source == "employer" or e.new_status in ["interviewing", "offer"])
            ),
            None,
        )
        if response:
            delays.append((response - start).total_seconds() / 86400)
    feedback_events = list(
        session.scalars(
            select(FeedbackEvent).where(FeedbackEvent.user_id == user_id, FeedbackEvent.actor == "candidate")
        )
    )
    confirmed = list(
        session.scalars(
            select(Suggestion).where(Suggestion.user_id == user_id, Suggestion.status == "confirmed")
        )
    )
    runs = list(
        session.scalars(select(MatchRun.id).where(MatchRun.user_id == user_id, MatchRun.kind == "search"))
    )
    recommended = set(session.scalars(select(MatchResult.job_id).where(MatchResult.run_id.in_(runs))))
    saved = {a.job_id for a in apps if a.job_id in recommended}
    return {
        "total_applications": len(apps),
        "applied_count": len(applied),
        "interview_count": len(interviewed),
        "offer_count": len(offers),
        "interview_conversion": len(interviewed) / len(applied) if applied else None,
        "offer_conversion": len(offers) / len(applied) if applied else None,
        "denominator": "Distinct opportunities with a recorded normal transition to Applied; corrections excluded.",
        "status_distribution": dict(Counter(a.status for a in apps)),
        "applications_over_time": dict(
            Counter(
                e.created_at.date().isoformat()
                for e in events
                if e.new_status == "applied" and e.event_type == "status_changed"
            )
        ),
        "average_response_days": sum(delays) / len(delays) if delays else None,
        "response_sample_size": len(delays),
        "candidate_rejection_reasons": dict(Counter(e.reason for e in feedback_events)),
        "confirmed_preference_changes": len(confirmed),
        "recommendations_saved": len(saved),
        "recommendations_not_saved": len(recommended - saved),
        "recommendations_denominator": len(recommended),
        "limitation": "Not-saved does not mean ignored. Small synthetic samples do not establish causation. Response timing uses recorded user events, not email monitoring.",
    }
