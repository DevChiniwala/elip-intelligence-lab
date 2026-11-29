"""Original follow-up regression fixture, not an observation of Elip internals."""

from datetime import UTC, timedelta
from time import perf_counter

from sqlalchemy import func, select

from app import introductions, memory
from app.config import settings
from app.db import now, uid
from app.models import Application, FeedbackEvent, InterviewMeeting, IntroductionRequest
from app.schemas import (
    DeliveryInput,
    FollowUpInput,
    IntroductionResponseInput,
    MeetingInput,
    MeetingOutcomeInput,
)


def run(session, user_id, app_id):
    if not settings().demo_mode:
        return {
            "fixture_version": "follow-up-v1",
            "probes": {},
            "passed": 0,
            "cases": 0,
            "duration_ms": 0,
            "evidence_class": "not_executed",
            "limitation": "The follow-up simulation suite is available in demo mode only; it was not executed.",
        }
    started = perf_counter()
    revision = memory.revision(session, user_id)
    first = introductions.record_meeting(
        session,
        user_id,
        app_id,
        MeetingInput(
            starts_at=(now() - timedelta(days=1)).replace(tzinfo=UTC),
            expected_application_version=session.get(Application, app_id).version,
            idempotency_key=uid(),
        ),
    )
    unknown = (
        introductions.availability(session, session.get(Application, app_id))["code"] == "outcome_unconfirmed"
    )
    introductions.meeting_outcome(
        session,
        user_id,
        app_id,
        first["id"],
        MeetingOutcomeInput(status="completed", expected_version=1, idempotency_key=uid()),
    )
    ready = introductions.collection(session, user_id, app_id)
    body = FollowUpInput(
        previous_meeting_id=first["id"],
        proposed_start_at=(now() + timedelta(days=2)).replace(tzinfo=UTC),
        expected_application_version=ready["application_version"],
        idempotency_key=uid(),
    )
    attempts = [introductions.create(session, user_id, app_id, body) for _ in range(3)]
    row = attempts[0]
    queued_hidden = not introductions.inbox(session, user_id)["requests"]
    failed = introductions.deliver(
        session,
        user_id,
        row["id"],
        DeliveryInput(expected_version=1, idempotency_key=uid(), outcome="temporary_failure"),
    )
    delivered = introductions.deliver(
        session,
        user_id,
        row["id"],
        DeliveryInput(expected_version=failed["delivery"]["version"], idempotency_key=uid()),
    )
    accepted = introductions.respond(
        session,
        user_id,
        row["id"],
        IntroductionResponseInput(decision="accepted", expected_version=1, idempotency_key=uid()),
    )
    probes = {
        "past_time_requires_confirmation": unknown,
        "follow_up_after_one_interview": len(ready["meetings"]) == 1 and ready["eligibility"]["eligible"],
        "three_retries_one_request": len({r["id"] for r in attempts}) == 1
        and session.scalar(
            select(func.count(IntroductionRequest.id)).where(IntroductionRequest.application_id == app_id)
        )
        == 1,
        "queued_notification_not_in_inbox": queued_hidden,
        "delivery_retry_preserves_request": failed["delivery"]["status"] == "failed"
        and delivered["delivery"]["status"] == "delivered"
        and delivered["id"] == row["id"],
        "acceptance_creates_separate_meeting": accepted["accepted_meeting_id"] != first["id"]
        and session.scalar(
            select(func.count(InterviewMeeting.id)).where(InterviewMeeting.application_id == app_id)
        )
        == 2,
        "previous_interview_preserved": session.get(InterviewMeeting, first["id"]).status == "completed",
        "memory_and_dislike_unchanged": memory.revision(session, user_id) == revision
        and not session.scalar(select(FeedbackEvent).where(FeedbackEvent.user_id == user_id)),
    }
    return {
        "fixture_version": "follow-up-v1",
        "probes": probes,
        "passed": sum(probes.values()),
        "cases": len(probes),
        "duration_ms": round((perf_counter() - started) * 1000, 2),
        "evidence_class": "executed_synthetic_fixture",
        "limitation": "Domain commands in a rolled-back savepoint; no real employer, notification delivery provider or Elip account is tested.",
    }
