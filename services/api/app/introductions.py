"""Follow-up interviews with an explicit, device-local simulated hiring team."""

from datetime import timedelta

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.config import settings
from app.db import naive, now, owned, uid
from app.errors import DomainError
from app.matching import fingerprint
from app.models import (
    Application,
    ApplicationEvent,
    InterviewMeeting,
    IntroductionEvent,
    IntroductionRequest,
    NotificationDelivery,
)
from app.schemas import (
    DeliveryInput,
    FollowUpInput,
    IntroductionResponseInput,
    IntroductionVersionCommand,
    MeetingInput,
    MeetingOutcomeInput,
)

ACTIVE = {"applied", "interviewing", "offer"}


def iso(value):
    return value.isoformat() + "Z" if value else None


def supported(app):
    return settings().demo_mode and bool(app.job_snapshot.get("synthetic"))


def eligible_application(app):
    if not supported(app):
        raise DomainError(
            403,
            "simulation_only",
            "Follow-up introductions are available for synthetic demo opportunities only. No real employers are contacted.",
        )
    if app.archived or app.status not in ACTIVE:
        raise DomainError(
            409,
            "application_inactive",
            "Use an active Applied, Interviewing or Offer application. Reopen it through the existing correction controls if appropriate.",
        )


def pending(session, app):
    return session.scalar(
        select(IntroductionRequest).where(
            IntroductionRequest.user_id == app.user_id,
            IntroductionRequest.application_id == app.id,
            IntroductionRequest.status == "pending",
        )
    )


def open_meeting(session, app):
    return session.scalar(
        select(InterviewMeeting).where(
            InterviewMeeting.user_id == app.user_id,
            InterviewMeeting.application_id == app.id,
            InterviewMeeting.status == "scheduled",
        )
    )


def latest_closed(session, app):
    return session.scalar(
        select(InterviewMeeting)
        .where(
            InterviewMeeting.user_id == app.user_id,
            InterviewMeeting.application_id == app.id,
            InterviewMeeting.status != "scheduled",
        )
        .order_by(
            InterviewMeeting.ends_at.desc(), InterviewMeeting.created_at.desc(), InterviewMeeting.id.desc()
        )
        .limit(1)
    )


def availability(session, app):
    if not supported(app):
        return {
            "eligible": False,
            "code": "simulation_only",
            "message": "This workflow simulates introductions for synthetic demo opportunities. Your reminder date still works independently.",
        }
    if app.archived or app.status not in ACTIVE:
        return {
            "eligible": False,
            "code": "application_inactive",
            "message": "Move or explicitly reopen this application to Applied, Interviewing or Offer first.",
        }
    request = pending(session, app)
    if request:
        return {
            "eligible": False,
            "code": "pending_request_exists",
            "request_id": request.id,
            "message": "A follow-up request already exists. Inspect or cancel it before requesting another.",
        }
    meeting = open_meeting(session, app)
    if meeting:
        past = meeting.ends_at <= now()
        return {
            "eligible": False,
            "code": "outcome_unconfirmed" if past else "meeting_upcoming",
            "meeting_id": meeting.id,
            "message": "The interview time has passed. Confirm its outcome before requesting a follow-up."
            if past
            else "A meeting is already scheduled. View it or record a cancellation before requesting another.",
        }
    previous = latest_closed(session, app)
    if not previous:
        return {
            "eligible": False,
            "code": "meeting_required",
            "message": "Record your first interview and confirm its outcome. A follow-up is available after one interview.",
        }
    return {
        "eligible": True,
        "code": "ready",
        "previous_meeting_id": previous.id,
        "message": "Request a follow-up"
        if previous.status == "completed"
        else "Request another meeting after the recorded cancellation or no-show.",
    }


def meeting_view(session, row):
    request_id = session.scalar(
        select(IntroductionRequest.id).where(
            IntroductionRequest.accepted_meeting_id == row.id, IntroductionRequest.user_id == row.user_id
        )
    )
    return {
        "id": row.id,
        "application_id": row.application_id,
        "previous_meeting_id": row.previous_meeting_id,
        "originating_request_id": request_id,
        "starts_at": iso(row.starts_at),
        "ends_at": iso(row.ends_at),
        "status": row.status,
        "source": row.source,
        "version": row.version,
        "created_at": iso(row.created_at),
        "outcome_confirmation_required": row.status == "scheduled" and row.ends_at <= now(),
    }


def event_view(row):
    return {
        "id": row.id,
        "application_id": row.application_id,
        "request_id": row.request_id,
        "meeting_id": row.meeting_id,
        "event_type": row.event_type,
        "actor": row.actor,
        "previous_status": row.previous_status,
        "new_status": row.new_status,
        "version": row.version,
        "created_at": iso(row.created_at),
    }


def request_view(session, row):
    delivery = session.scalar(
        select(NotificationDelivery).where(
            NotificationDelivery.request_id == row.id, NotificationDelivery.user_id == row.user_id
        )
    )
    return {
        "id": row.id,
        "application_id": row.application_id,
        "previous_meeting_id": row.previous_meeting_id,
        "accepted_meeting_id": row.accepted_meeting_id,
        "proposed_start_at": iso(row.proposed_start_at),
        "duration_minutes": row.duration_minutes,
        "message": row.message,
        "status": row.status,
        "response_reason": row.response_reason,
        "version": row.version,
        "created_at": iso(row.created_at),
        "simulation": True,
        "delivery": {
            "id": delivery.id,
            "status": delivery.status,
            "channel": delivery.channel,
            "attempts": delivery.attempts,
            "version": delivery.version,
            "last_error_code": delivery.last_error_code,
            "delivered_at": iso(delivery.delivered_at),
        }
        if delivery
        else None,
    }


def detail(session, user_id, request_id):
    row = owned(session, IntroductionRequest, request_id, user_id)
    return {
        **request_view(session, row),
        "events": [
            event_view(e)
            for e in session.scalars(
                select(IntroductionEvent)
                .where(IntroductionEvent.user_id == user_id, IntroductionEvent.request_id == row.id)
                .order_by(IntroductionEvent.created_at, IntroductionEvent.id)
            )
        ],
    }


def operation_hash(action, target, body):
    return fingerprint(
        {
            "action": action,
            "target": target,
            "input": body.model_dump(
                mode="json", exclude={"idempotency_key", "expected_version", "expected_application_version"}
            ),
        }
    )


def replay(session, user_id, action, target, body):
    event = session.scalar(
        select(IntroductionEvent).where(
            IntroductionEvent.user_id == user_id, IntroductionEvent.idempotency_key == body.idempotency_key
        )
    )
    if event and event.payload_hash != operation_hash(action, target, body):
        raise DomainError(
            409,
            "idempotency_conflict",
            "This operation key belongs to different input. Refresh and use a new key for a different action.",
        )
    return event


def bump(session, app, expected, event_type, actor="user"):
    changed = session.execute(
        update(Application)
        .where(Application.id == app.id, Application.user_id == app.user_id, Application.version == expected)
        .values(version=expected + 1)
        .execution_options(synchronize_session=False)
    ).rowcount
    if not changed:
        raise DomainError(
            409,
            "application_conflict",
            "The application changed. Refresh and check existing requests before retrying.",
            retryable=True,
        )
    session.add(
        ApplicationEvent(
            application_id=app.id,
            user_id=app.user_id,
            event_type=event_type,
            previous_status=app.status,
            new_status=app.status,
            version=expected + 1,
            source=actor,
            idempotency_key=uid(),
        )
    )
    session.flush()
    session.refresh(app)


def append_event(
    session,
    app,
    action,
    target,
    body,
    new_status,
    version,
    *,
    previous_status=None,
    request_id=None,
    meeting_id=None,
    actor="candidate",
):
    session.add(
        IntroductionEvent(
            user_id=app.user_id,
            application_id=app.id,
            request_id=request_id,
            meeting_id=meeting_id,
            event_type=action,
            actor=actor,
            previous_status=previous_status,
            new_status=new_status,
            version=version,
            idempotency_key=body.idempotency_key,
            payload_hash=operation_hash(action, target, body),
        )
    )
    session.flush()


def collection(session, user_id, app_id, before=None, limit=50):
    app = owned(session, Application, app_id, user_id)
    statement = select(IntroductionRequest).where(
        IntroductionRequest.user_id == user_id, IntroductionRequest.application_id == app.id
    )
    if before:
        anchor = owned(session, IntroductionRequest, before, user_id)
        if anchor.application_id != app.id:
            raise DomainError(404, "not_found", "Cursor does not belong to this application.")
        statement = statement.where(
            (IntroductionRequest.created_at < anchor.created_at)
            | ((IntroductionRequest.created_at == anchor.created_at) & (IntroductionRequest.id < anchor.id))
        )
    rows = list(
        session.scalars(
            statement.order_by(IntroductionRequest.created_at.desc(), IntroductionRequest.id.desc()).limit(
                limit + 1
            )
        )
    )
    return {
        "application_version": app.version,
        "eligibility": availability(session, app),
        "meetings": [
            meeting_view(session, m)
            for m in session.scalars(
                select(InterviewMeeting)
                .where(InterviewMeeting.user_id == user_id, InterviewMeeting.application_id == app.id)
                .order_by(InterviewMeeting.starts_at.desc(), InterviewMeeting.id.desc())
            )
        ],
        "requests": [request_view(session, row) for row in rows[:limit]],
        "next_cursor": rows[limit - 1].id if len(rows) > limit else None,
        "events": [
            event_view(e)
            for e in session.scalars(
                select(IntroductionEvent)
                .where(IntroductionEvent.user_id == user_id, IntroductionEvent.application_id == app.id)
                .order_by(IntroductionEvent.created_at.desc(), IntroductionEvent.id.desc())
                .limit(100)
            )
        ],
    }


def by_key(session, user_id, app_id, key):
    owned(session, Application, app_id, user_id)
    event = session.scalar(
        select(IntroductionEvent).where(
            IntroductionEvent.user_id == user_id,
            IntroductionEvent.application_id == app_id,
            IntroductionEvent.idempotency_key == key,
            IntroductionEvent.event_type == "follow_up_requested",
        )
    )
    if not event:
        raise DomainError(
            404,
            "operation_not_found",
            "No saved request was found for this operation key. Retrying with the same key is safe.",
            retryable=True,
        )
    return detail(session, user_id, event.request_id)


def record_meeting(
    session: Session, user_id: str, app_id: str, body: MeetingInput, *, source="user_recorded"
):
    app = owned(session, Application, app_id, user_id)
    event = replay(session, user_id, "meeting_recorded", app_id, body)
    if event:
        return {
            **meeting_view(session, owned(session, InterviewMeeting, event.meeting_id, user_id)),
            "replayed": True,
        }
    eligible_application(app)
    start = naive(body.starts_at)
    end = start + timedelta(minutes=body.duration_minutes)
    if body.status in {"completed", "no_show"} and end > now():
        raise DomainError(
            422, "meeting_not_finished", "A future interview cannot be marked completed or no-show."
        )
    if body.status == "scheduled" and (open_meeting(session, app) or pending(session, app)):
        raise DomainError(
            409,
            "meeting_or_request_exists",
            "An open meeting or pending request already exists. Inspect it before recording another scheduled meeting.",
        )
    bump(session, app, body.expected_application_version, "meeting_recorded")
    row = InterviewMeeting(
        user_id=user_id,
        application_id=app.id,
        starts_at=start,
        ends_at=end,
        status=body.status,
        source=source,
    )
    session.add(row)
    session.flush()
    append_event(session, app, "meeting_recorded", app_id, body, row.status, 1, meeting_id=row.id)
    return meeting_view(session, row)


def meeting_outcome(session, user_id, app_id, meeting_id, body: MeetingOutcomeInput):
    app = owned(session, Application, app_id, user_id)
    row = owned(session, InterviewMeeting, meeting_id, user_id)
    if row.application_id != app.id:
        raise DomainError(404, "not_found", "Interview not found in this application.")
    if replay(session, user_id, "meeting_outcome", meeting_id, body):
        return {**meeting_view(session, row), "replayed": True}
    if not supported(app):
        raise DomainError(
            403, "simulation_only", "Meeting simulation is available on synthetic demo opportunities only."
        )
    if row.status != "scheduled":
        raise DomainError(
            409, "meeting_closed", "This outcome is already recorded; its history is preserved."
        )
    if body.status != "cancelled" and row.ends_at > now():
        raise DomainError(
            422, "meeting_not_finished", "Confirm completion or no-show after the scheduled end time."
        )
    changed = session.execute(
        update(InterviewMeeting)
        .where(
            InterviewMeeting.id == row.id,
            InterviewMeeting.version == body.expected_version,
            InterviewMeeting.status == "scheduled",
        )
        .values(status=body.status, version=body.expected_version + 1)
        .execution_options(synchronize_session=False)
    ).rowcount
    if not changed:
        raise DomainError(
            409,
            "meeting_conflict",
            "The meeting changed. Refresh before recording its outcome.",
            retryable=True,
        )
    bump(session, app, app.version, "meeting_outcome")
    append_event(
        session,
        app,
        "meeting_outcome",
        meeting_id,
        body,
        body.status,
        body.expected_version + 1,
        previous_status="scheduled",
        meeting_id=row.id,
    )
    session.refresh(row)
    return meeting_view(session, row)


def create(session, user_id, app_id, body: FollowUpInput):
    app = owned(session, Application, app_id, user_id)
    event = replay(session, user_id, "follow_up_requested", app_id, body)
    if event:
        return {**detail(session, user_id, event.request_id), "replayed": True}
    previous = owned(session, InterviewMeeting, body.previous_meeting_id, user_id)
    if previous.application_id != app.id:
        raise DomainError(404, "not_found", "Previous interview not found in this application.")
    eligible_application(app)
    state = availability(session, app)
    if not state["eligible"]:
        raise DomainError(409, state["code"], state["message"], details=state)
    if state["previous_meeting_id"] != previous.id:
        raise DomainError(
            409,
            "stale_meeting",
            "A newer closed interview exists. Refresh before requesting the next meeting.",
        )
    start = naive(body.proposed_start_at)
    if start <= now():
        raise DomainError(422, "proposed_time_elapsed", "Choose a future time for the new meeting.")
    bump(session, app, body.expected_application_version, "follow_up_requested")
    row = IntroductionRequest(
        user_id=user_id,
        application_id=app.id,
        previous_meeting_id=previous.id,
        proposed_start_at=start,
        duration_minutes=body.duration_minutes,
        message=body.message,
    )
    session.add(row)
    session.flush()
    session.add(NotificationDelivery(user_id=user_id, request_id=row.id))
    append_event(session, app, "follow_up_requested", app_id, body, "pending", 1, request_id=row.id)
    return detail(session, user_id, row.id)


def request_guard(session, row, expected, status):
    changed = session.execute(
        update(IntroductionRequest)
        .where(
            IntroductionRequest.id == row.id,
            IntroductionRequest.user_id == row.user_id,
            IntroductionRequest.version == expected,
            IntroductionRequest.status == "pending",
        )
        .values(status=status, version=expected + 1)
        .execution_options(synchronize_session=False)
    ).rowcount
    if not changed:
        raise DomainError(
            409,
            "request_conflict",
            "The request changed. Refresh its current status before retrying.",
            retryable=True,
        )


def cancel(session, user_id, request_id, body: IntroductionVersionCommand):
    row = owned(session, IntroductionRequest, request_id, user_id)
    if replay(session, user_id, "request_cancelled", request_id, body):
        return {**detail(session, user_id, row.id), "replayed": True}
    app = owned(session, Application, row.application_id, user_id)
    request_guard(session, row, body.expected_version, "cancelled")
    bump(session, app, app.version, "follow_up_cancelled")
    delivery = session.scalar(select(NotificationDelivery).where(NotificationDelivery.request_id == row.id))
    if delivery.status != "delivered":
        delivery.status, delivery.version = "cancelled", delivery.version + 1
    append_event(
        session,
        app,
        "request_cancelled",
        request_id,
        body,
        "cancelled",
        body.expected_version + 1,
        previous_status="pending",
        request_id=row.id,
    )
    session.refresh(row)
    return detail(session, user_id, row.id)


def deliver(session, user_id, request_id, body: DeliveryInput):
    row = owned(session, IntroductionRequest, request_id, user_id)
    if replay(session, user_id, "delivery_attempt", request_id, body):
        return {**detail(session, user_id, row.id), "replayed": True}
    app = owned(session, Application, row.application_id, user_id)
    eligible_application(app)
    if row.status != "pending":
        raise DomainError(
            409, "request_closed", "This request is no longer pending. No notification was delivered."
        )
    delivery = session.scalar(
        select(NotificationDelivery).where(
            NotificationDelivery.user_id == user_id, NotificationDelivery.request_id == row.id
        )
    )
    before = delivery.status
    status = "failed" if body.outcome == "temporary_failure" else "delivered"
    # Serializes delivery with cancellation, application closure and simulated responses.
    bump(session, app, app.version, "delivery_attempt", actor="demo_adapter")
    changed = session.execute(
        update(NotificationDelivery)
        .where(
            NotificationDelivery.id == delivery.id,
            NotificationDelivery.version == body.expected_version,
            NotificationDelivery.status.in_(["queued", "failed"]),
        )
        .values(
            status=status,
            version=body.expected_version + 1,
            attempts=NotificationDelivery.attempts + 1,
            last_error_code="simulated_delivery_failure" if status == "failed" else None,
            delivered_at=now() if status == "delivered" else None,
        )
        .execution_options(synchronize_session=False)
    ).rowcount
    if not changed:
        raise DomainError(
            409,
            "delivery_conflict",
            "Delivery state changed. Refresh; do not create another introduction request.",
            retryable=True,
        )
    append_event(
        session,
        app,
        "delivery_attempt",
        request_id,
        body,
        status,
        body.expected_version + 1,
        previous_status=before,
        request_id=row.id,
        actor="demo_adapter",
    )
    session.refresh(delivery)
    return detail(session, user_id, row.id)


def respond(session, user_id, request_id, body: IntroductionResponseInput):
    row = owned(session, IntroductionRequest, request_id, user_id)
    if replay(session, user_id, "team_response", request_id, body):
        return {**detail(session, user_id, row.id), "replayed": True}
    app = owned(session, Application, row.application_id, user_id)
    eligible_application(app)
    delivery = session.scalar(select(NotificationDelivery).where(NotificationDelivery.request_id == row.id))
    if delivery.status != "delivered":
        raise DomainError(
            409, "delivery_pending", "Deliver the saved request to the demo inbox before responding."
        )
    if body.decision == "accepted" and row.proposed_start_at <= now():
        raise DomainError(
            422,
            "proposed_time_elapsed",
            "The proposed time has passed. Cancel this request and choose a future time.",
        )
    if body.decision == "accepted" and open_meeting(session, app):
        raise DomainError(
            409, "meeting_upcoming", "An open meeting already exists. Refresh and inspect its outcome."
        )
    request_guard(session, row, body.expected_version, body.decision)
    bump(session, app, app.version, "follow_up_response", actor="demo_hiring_team")
    session.refresh(row)
    row.response_reason = body.reason
    if body.decision == "accepted":
        meeting = InterviewMeeting(
            user_id=user_id,
            application_id=app.id,
            previous_meeting_id=row.previous_meeting_id,
            starts_at=row.proposed_start_at,
            ends_at=row.proposed_start_at + timedelta(minutes=row.duration_minutes),
            source="demo_hiring_team",
        )
        session.add(meeting)
        session.flush()
        row.accepted_meeting_id = meeting.id
    append_event(
        session,
        app,
        "team_response",
        request_id,
        body,
        body.decision,
        body.expected_version + 1,
        previous_status="pending",
        request_id=row.id,
        meeting_id=row.accepted_meeting_id,
        actor="demo_hiring_team",
    )
    return detail(session, user_id, row.id)


def inbox(session, user_id):
    if not settings().demo_mode:
        raise DomainError(
            403, "simulation_only", "The simulated hiring-team inbox is disabled outside demo mode."
        )
    rows = session.execute(
        select(IntroductionRequest, Application)
        .join(Application, Application.id == IntroductionRequest.application_id)
        .join(NotificationDelivery, NotificationDelivery.request_id == IntroductionRequest.id)
        .where(
            IntroductionRequest.user_id == user_id,
            Application.user_id == user_id,
            NotificationDelivery.status == "delivered",
        )
        .order_by(IntroductionRequest.created_at.desc())
        .limit(100)
    ).all()
    return {
        "simulation": True,
        "requests": [
            {
                **request_view(session, row),
                "job_title": app.job_snapshot["title"],
                "company": app.job_snapshot["company"],
            }
            for row, app in rows
        ],
    }


def export(session, user_id):
    return {
        "meetings": [
            meeting_view(session, m)
            for m in session.scalars(select(InterviewMeeting).where(InterviewMeeting.user_id == user_id))
        ],
        "requests": [
            detail(session, user_id, r.id)
            for r in session.scalars(
                select(IntroductionRequest).where(IntroductionRequest.user_id == user_id)
            )
        ],
        "events": [
            event_view(e)
            for e in session.scalars(select(IntroductionEvent).where(IntroductionEvent.user_id == user_id))
        ],
    }
