from datetime import datetime, timedelta

from sqlalchemy import delete, func, select, update
from sqlalchemy.orm import Session

from app.db import naive, now, owned
from app.errors import DomainError
from app.models import Message, Preference, PreferenceSource, PreferenceVersion, User
from app.schemas import PreferenceInput


def revision(session: Session, user_id: str) -> int:
    return session.scalar(select(User.revision).where(User.id == user_id))


def guard(session: Session, user_id: str, expected: int):
    changed = session.execute(
        update(User)
        .where(User.id == user_id, User.revision == expected)
        .values(revision=expected + 1)
        .execution_options(synchronize_session=False)
    ).rowcount
    if not changed:
        raise DomainError(409, "memory_conflict", "Career memory changed. Refresh and create a new preview.")


def serialize(session: Session, version: PreferenceVersion) -> dict:
    source = session.scalar(select(PreferenceSource).where(PreferenceSource.version_id == version.id))
    return {
        "id": version.preference_id,
        "version_id": version.id,
        "user_id": version.user_id,
        "category": version.category,
        "value": version.value,
        "constraint_type": version.constraint_type,
        "confidence": version.confidence,
        "source_type": version.source_type,
        "source_text": source.source_text if source else "",
        "source_reference": source.source_reference if source else None,
        "valid_from": version.valid_from.isoformat(),
        "valid_to": version.valid_to.isoformat() if version.valid_to else None,
        "recorded_at": version.recorded_at.isoformat(),
        "superseded_at": version.superseded_at.isoformat() if version.superseded_at else None,
        "version": version.version,
        "status": version.status,
        "supersedes_id": version.supersedes_id,
    }


def active(
    session: Session, user_id: str, valid_at: datetime | None = None, known_at: datetime | None = None
) -> list[dict]:
    valid, known = naive(valid_at) if valid_at else now(), naive(known_at) if known_at else now()
    records = session.scalars(
        select(PreferenceVersion)
        .where(
            PreferenceVersion.user_id == user_id,
            PreferenceVersion.recorded_at <= known,
            (PreferenceVersion.superseded_at.is_(None) | (PreferenceVersion.superseded_at > known)),
            PreferenceVersion.valid_from <= valid,
            (PreferenceVersion.valid_to.is_(None) | (PreferenceVersion.valid_to > valid)),
        )
        .order_by(PreferenceVersion.version.desc())
    ).all()
    # First select the transaction-time version; an expired replacement never revives its predecessor.
    current = {}
    for record in records:
        if record.preference_id not in current and (
            record.superseded_at is None or record.superseded_at > known
        ):
            current[record.preference_id] = record
    return [
        serialize(session, v)
        for v in current.values()
        if v.value and v.valid_from <= valid and (v.valid_to is None or v.valid_to > valid)
    ]


def history(session: Session, user_id: str, preference_id: str) -> list[dict]:
    owned(session, Preference, preference_id, user_id)
    return [
        serialize(session, v)
        for v in session.scalars(
            select(PreferenceVersion)
            .where(PreferenceVersion.preference_id == preference_id)
            .order_by(PreferenceVersion.version.desc())
        )
    ]


def materialize(old: dict | None, change: PreferenceInput) -> dict:
    data = change.model_dump(mode="json")
    if change.operation != "replace" and old:
        data["valid_to"] = data["valid_to"] or old.get("valid_to")
        data["value"] = (
            list(dict.fromkeys([*old["value"], *change.value]))
            if change.operation == "add"
            else [v for v in old["value"] if v not in change.value]
        )
        data["constraint_type"] = old["constraint_type"]
    elif change.operation == "remove":
        data["value"] = []
    return data


def resolve(current: list[dict], changes: list[PreferenceInput]) -> list[dict]:
    result = {p["category"]: p for p in current}
    if len({p.category for p in changes}) != len(changes):
        raise DomainError(422, "duplicate_category", "Provide only one update per preference category.")
    for change in changes:
        old = result.get(change.category)
        if old and old["source_type"] != "inferred" and change.source_type == "inferred":
            raise DomainError(
                409, "explicit_precedence", "An inferred preference cannot replace an explicit preference."
            )
        result[change.category] = {
            **materialize(old, change),
            "id": old["id"] if old else f"proposed:{change.category}",
            "version": old["version"] + 1 if old else 1,
        }
    clock = now()
    return [
        p
        for p in result.values()
        if p["value"]
        and (not p.get("valid_from") or naive(datetime.fromisoformat(p["valid_from"])) <= clock)
        and (not p.get("valid_to") or naive(datetime.fromisoformat(p["valid_to"])) > clock)
    ]


def apply(session: Session, user_id: str, changes: list[PreferenceInput], expected: int) -> list[dict]:
    current = active(session, user_id)
    resolve(current, changes)
    guard(session, user_id, expected)
    latest = session.scalar(
        select(func.max(PreferenceVersion.recorded_at)).where(PreferenceVersion.user_id == user_id)
    )
    stamp = max(now(), latest + timedelta(microseconds=1)) if latest else now()
    for change in changes:
        materialized = materialize(
            next((p for p in current if p["category"] == change.category), None), change
        )
        pref = session.scalar(
            select(Preference).where(Preference.user_id == user_id, Preference.category == change.category)
        )
        if pref is None:
            pref = Preference(user_id=user_id, category=change.category)
            session.add(pref)
            session.flush()
        old = session.scalar(
            select(PreferenceVersion)
            .where(PreferenceVersion.preference_id == pref.id)
            .order_by(PreferenceVersion.version.desc())
            .limit(1)
        )
        if old and old.source_type != "inferred" and change.source_type == "inferred":
            raise DomainError(
                409, "explicit_precedence", "An inferred preference cannot supersede explicit history."
            )
        if old:
            old.superseded_at, old.status = stamp, "superseded"
        version = PreferenceVersion(
            preference_id=pref.id,
            user_id=user_id,
            category=change.category,
            value=materialized["value"],
            constraint_type=materialized["constraint_type"],
            confidence=change.confidence,
            source_type=change.source_type,
            valid_from=naive(change.valid_from) if change.valid_from else stamp,
            valid_to=naive(datetime.fromisoformat(materialized["valid_to"]))
            if materialized["valid_to"]
            else None,
            recorded_at=stamp,
            version=old.version + 1 if old else 1,
            supersedes_id=old.id if old else None,
            status="active" if materialized["value"] else "retracted",
        )
        if version.valid_to and version.valid_to <= version.valid_from:
            raise DomainError(422, "invalid_validity", "The expiration must follow the start time.")
        session.add(version)
        session.flush()
        session.add(
            PreferenceSource(
                version_id=version.id,
                user_id=user_id,
                source_text=change.source_text,
                source_reference=change.source_reference,
            )
        )
    session.flush()
    return active(session, user_id)


def redact_derived(session: Session, user_id: str):
    """Erase copied personal values, not merely deactivate their authority."""
    from app.models import (
        Application,
        CareerItemVersion,
        EvaluationRun,
        MatchRun,
        MemoryDocument,
        ResumeReview,
        Suggestion,
    )

    for row in session.scalars(select(MatchRun).where(MatchRun.user_id == user_id)):
        row.metadata_json = {"privacy_redacted": True}
        row.status = "redacted"
    from app.models import MatchExplanation, MatchResult

    result_ids = select(MatchResult.id).join(MatchRun).where(MatchRun.user_id == user_id)
    session.execute(delete(MatchExplanation).where(MatchExplanation.id.in_(result_ids)))
    session.execute(
        delete(MatchResult).where(
            MatchResult.run_id.in_(select(MatchRun.id).where(MatchRun.user_id == user_id))
        )
    )
    for row in session.scalars(select(Application).where(Application.user_id == user_id)):
        row.original_match = {"privacy_redacted": True}
    for row in session.scalars(select(Message).where(Message.user_id == user_id)):
        row.text, row.extraction = "[removed by privacy request]", {}
    for row in session.scalars(select(PreferenceSource).where(PreferenceSource.user_id == user_id)):
        row.source_text = "[source removed by privacy request]"
    for row in session.scalars(select(Suggestion).where(Suggestion.user_id == user_id)):
        row.proposal, row.status = {}, "redacted"
    session.execute(delete(EvaluationRun).where(EvaluationRun.user_id == user_id))
    session.execute(delete(ResumeReview).where(ResumeReview.user_id == user_id))
    session.execute(delete(MemoryDocument).where(MemoryDocument.user_id == user_id))
    for row in session.scalars(select(CareerItemVersion).where(CareerItemVersion.user_id == user_id)):
        row.data = {**row.data, "source_text": "[source removed by privacy request]", "provenance": []}


def remove(session: Session, user_id: str, preference_id: str, expected: int):
    pref = owned(session, Preference, preference_id, user_id)
    guard(session, user_id, expected)
    session.delete(pref)
    redact_derived(session, user_id)
    session.flush()
