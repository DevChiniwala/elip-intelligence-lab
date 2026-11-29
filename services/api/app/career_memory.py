"""Independent, temporal career items and their deterministic matching adapters."""

import re
from copy import deepcopy
from datetime import datetime, timedelta

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.db import naive, now, owned
from app.errors import DomainError
from app.models import CareerItem, CareerItemVersion
from app.schemas import CareerItemInput
from app.vocabulary import normalize


def serialize(item: CareerItem, version: CareerItemVersion) -> dict:
    return {
        **version.data,
        "id": item.id,
        "kind": item.kind,
        "version_id": version.id,
        "version": version.version,
        "status": "superseded" if version.superseded_at else version.status,
        "valid_from": version.valid_from.isoformat(),
        "valid_to": version.valid_to.isoformat() if version.valid_to else None,
        "recorded_at": version.recorded_at.isoformat(),
        "superseded_at": version.superseded_at.isoformat() if version.superseded_at else None,
    }


def active(
    session: Session, user_id: str, valid_at: datetime | None = None, known_at: datetime | None = None
) -> list[dict]:
    valid, known = naive(valid_at) if valid_at else now(), naive(known_at) if known_at else now()
    rows = session.execute(
        select(CareerItem, CareerItemVersion)
        .join(CareerItemVersion, CareerItem.id == CareerItemVersion.item_id)
        .where(
            CareerItem.user_id == user_id,
            CareerItemVersion.recorded_at <= known,
            (CareerItemVersion.superseded_at.is_(None) | (CareerItemVersion.superseded_at > known)),
            CareerItemVersion.valid_from <= valid,
            (CareerItemVersion.valid_to.is_(None) | (CareerItemVersion.valid_to > valid)),
            CareerItemVersion.status != "retracted",
        )
        .order_by(CareerItem.created_at, CareerItem.id)
    ).all()
    return [serialize(item, version) for item, version in rows]


def history(session: Session, user_id: str, item_id: str) -> list[dict]:
    item = owned(session, CareerItem, item_id, user_id)
    return [
        serialize(item, version)
        for version in session.scalars(
            select(CareerItemVersion)
            .where(CareerItemVersion.item_id == item.id)
            .order_by(CareerItemVersion.version.desc())
        )
    ]


def resolve(
    session: Session,
    user_id: str,
    current: list[dict],
    operations: list[CareerItemInput],
    clock: datetime | None = None,
) -> list[dict]:
    result = {item["id"]: deepcopy(item) for item in current}
    touched = set()
    for index, operation in enumerate(operations):
        key = operation.id
        if key:
            item = owned(session, CareerItem, key, user_id)
            if item.kind != operation.kind:
                raise DomainError(422, "item_kind", "A memory item's kind cannot change during an edit.")
        else:
            duplicate = next(
                (
                    item
                    for item in result.values()
                    if item["kind"] == operation.kind
                    and " ".join(item["text"].lower().split()) == " ".join(operation.text.lower().split())
                ),
                None,
            )
            key = duplicate["id"] if duplicate else f"proposed:item:{index}"
        if key in touched:
            raise DomainError(422, "duplicate_item", "Change a memory item only once in a preview.")
        touched.add(key)
        old = result.get(key)
        if old and old.get("source_type") != "inferred" and operation.source_type == "inferred":
            raise DomainError(
                409, "explicit_precedence", "An inferred item cannot replace explicit career context."
            )
        if operation.operation == "retract":
            result.pop(key, None)
        else:
            result[key] = {
                **operation.model_dump(mode="json"),
                "id": key,
                "version": old["version"] + 1 if old else 1,
                "status": "active",
            }
    stamp = clock or now()
    return [
        item
        for item in result.values()
        if (not item.get("valid_from") or naive(datetime.fromisoformat(item["valid_from"])) <= stamp)
        and (not item.get("valid_to") or naive(datetime.fromisoformat(item["valid_to"])) > stamp)
    ]


def apply(session: Session, user_id: str, operations: list[CareerItemInput]):
    """Called only inside the shared preview commit after its single revision guard."""
    current = active(session, user_id)
    resolved = resolve(session, user_id, current, operations)
    for operation in operations:
        key = operation.id
        if not key:
            duplicate = next(
                (
                    item
                    for item in current
                    if item["kind"] == operation.kind
                    and " ".join(item["text"].lower().split()) == " ".join(operation.text.lower().split())
                ),
                None,
            )
            key = duplicate["id"] if duplicate else None
        item = (
            owned(session, CareerItem, key, user_id)
            if key
            else CareerItem(user_id=user_id, kind=operation.kind)
        )
        if not key:
            session.add(item)
            session.flush()
        old = session.scalar(
            select(CareerItemVersion)
            .where(CareerItemVersion.item_id == item.id)
            .order_by(CareerItemVersion.version.desc())
            .limit(1)
        )
        stamp = now()
        if old:
            stamp = max(stamp, old.recorded_at + timedelta(microseconds=1))
            old.superseded_at = stamp
        data = operation.model_dump(
            mode="json", exclude={"id", "kind", "operation", "valid_from", "valid_to"}
        )
        provenance = list(old.data.get("provenance", []) if old else [])
        source = {"source_text": operation.source_text, "source_reference": operation.source_reference}
        if source not in provenance:
            provenance.append(source)
        data["provenance"] = provenance
        start = naive(operation.valid_from) if operation.valid_from else stamp
        end = naive(operation.valid_to) if operation.valid_to else None
        if end and end <= start:
            raise DomainError(422, "invalid_validity", "The memory expiration must follow its start.")
        session.add(
            CareerItemVersion(
                item_id=item.id,
                user_id=user_id,
                data=data,
                version=old.version + 1 if old else 1,
                status="retracted" if operation.operation == "retract" else "active",
                valid_from=start,
                valid_to=end,
                recorded_at=stamp,
            )
        )
        session.flush()
    return resolved


def remove(session: Session, user_id: str, item_id: str, expected_revision: int):
    from app import memory

    item = owned(session, CareerItem, item_id, user_id)
    memory.guard(session, user_id, expected_revision)
    session.execute(delete(CareerItemVersion).where(CareerItemVersion.item_id == item.id))
    session.delete(item)
    memory.redact_derived(session, user_id)
    session.flush()


def profile_context(profile: dict, items: list[dict]) -> dict:
    effective = deepcopy(profile)
    effective["_base_skills"] = list(profile["skills"])
    effective["_memory_items"] = items
    effective["_skill_sources"] = {}
    effective["_intent_sources"] = {}
    for item in items:
        if item["kind"] == "avoidance":
            continue
        if re.search(
            r"\b(?:no experience|not experienced|never (?:used|worked with)|haven't (?:used|worked with)|have not (?:used|worked with)|not proficient)\b",
            item["text"],
            re.I,
        ):
            continue
        for term in item.get("terms", []):
            term = normalize(term, "skill")
            destination = (
                "_skill_sources"
                if (
                    item["kind"] == "skill"
                    and item.get("claim_type") == "experienced"
                    and item.get("source_type") != "inferred"
                )
                else "_intent_sources"
            )
            effective[destination].setdefault(term, []).append(
                {
                    "id": item["id"],
                    "title": item["title"],
                    "version_id": item.get("version_id"),
                    "source_text": item["source_text"],
                }
            )
    effective["skills"] = list(dict.fromkeys([*profile["skills"], *effective["_skill_sources"]]))
    return effective


def constraints(items: list[dict]) -> list[dict]:
    return [
        {
            "id": item["id"],
            "category": "excluded_term",
            "value": item["terms"],
            "target": item.get("target", "keyword"),
            "constraint_type": "hard",
            "source_type": item["source_type"],
        }
        for item in items
        if item["kind"] == "avoidance" and item["constraint_type"] == "hard"
    ]
