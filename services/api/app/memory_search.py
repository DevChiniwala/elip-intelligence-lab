"""Source-cited memory retrieval. Retrieved text never becomes constraint authority."""

import hashlib
import json
from time import perf_counter

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app import vocabulary
from app.db import now
from app.models import (
    CareerItem,
    CareerItemVersion,
    MemoryDocument,
    Message,
    PreferenceSource,
    PreferenceVersion,
)


def model_id():
    return "career-feature-hash-128:v2:" + vocabulary.identity()[:16]


def rebuild(session: Session, user_id: str, force: bool = False) -> dict:
    """Idempotent backfill; titles/sources remain rebuildable, not a second authority."""
    start = perf_counter()
    existing = {
        row.id: row
        for row in session.scalars(select(MemoryDocument).where(MemoryDocument.user_id == user_id))
    }
    seen = set()
    added = 0

    def add(
        kind,
        source_id,
        title,
        content,
        metadata,
        recorded_at,
        valid_from=None,
        valid_to=None,
        superseded_at=None,
        retracted=False,
    ):
        nonlocal added
        key = hashlib.sha256(f"{user_id}:{kind}:{source_id}".encode()).hexdigest()
        seen.add(key)
        row = existing.get(key)
        signature = hashlib.sha256(
            json.dumps(
                [title, content, metadata, str(valid_from), str(valid_to), str(superseded_at), retracted],
                sort_keys=True,
            ).encode()
        ).hexdigest()
        if (
            row
            and row.model_id == model_id()
            and row.metadata_json.get("signature") == signature
            and not force
        ):
            return
        if not row:
            row = MemoryDocument(id=key, user_id=user_id, source_kind=kind, source_id=source_id)
            session.add(row)
        row.title, row.content = title[:200], content
        row.search_text = vocabulary.expand(content)
        row.embedding = vocabulary.local_embedding(content)
        row.model_id = model_id()
        row.metadata_json = {**metadata, "signature": signature, "terms": sorted(vocabulary.terms(content))}
        row.recorded_at, row.valid_from, row.valid_to = recorded_at, valid_from, valid_to
        row.superseded_at, row.retracted = superseded_at, retracted
        added += 1

    for version, source in session.execute(
        select(PreferenceVersion, PreferenceSource)
        .outerjoin(PreferenceSource, PreferenceSource.version_id == PreferenceVersion.id)
        .where(PreferenceVersion.user_id == user_id)
    ):
        quote = source.source_text if source else ""
        add(
            "preference",
            version.id,
            version.category,
            " ".join([version.category, *version.value, quote]),
            {
                "record_id": version.preference_id,
                "quote": quote,
                "version": version.version,
                "source_reference": source.source_reference if source else None,
            },
            version.recorded_at,
            version.valid_from,
            version.valid_to,
            version.superseded_at,
            not bool(version.value),
        )
    for item, version in session.execute(
        select(CareerItem, CareerItemVersion)
        .join(CareerItemVersion, CareerItemVersion.item_id == CareerItem.id)
        .where(CareerItem.user_id == user_id)
    ):
        data = version.data
        add(
            "item",
            version.id,
            data["title"],
            " ".join([data["title"], data["text"], *data.get("terms", [])]),
            {
                "record_id": item.id,
                "item_kind": item.kind,
                "quote": data["source_text"],
                "version": version.version,
                "source_reference": data.get("source_reference"),
                "claim_type": data.get("claim_type"),
            },
            version.recorded_at,
            version.valid_from,
            version.valid_to,
            version.superseded_at,
            version.status == "retracted",
        )
    for message in session.scalars(select(Message).where(Message.user_id == user_id)):
        if message.text.startswith("[removed by privacy request]"):
            continue
        add(
            "conversation",
            message.id,
            message.text[:100],
            message.text,
            {
                "record_id": message.conversation_id,
                "quote": message.text,
                "source_reference": f"message:{message.id}",
                "scope": message.extraction.get("scope", "remember"),
            },
            message.created_at,
        )
    obsolete = set(existing) - seen
    if obsolete:
        session.execute(
            delete(MemoryDocument).where(MemoryDocument.user_id == user_id, MemoryDocument.id.in_(obsolete))
        )
    session.flush()
    return {
        "documents": len(seen),
        "updated": added,
        "complete": True,
        "model_id": model_id(),
        "catalog_hash": vocabulary.identity(),
        "index_ms": round((perf_counter() - start) * 1000, 2),
    }


def search(session: Session, user_id: str, query: str, scope: str = "current", limit: int = 10) -> dict:
    start = perf_counter()
    index = rebuild(session, user_id)
    stamp = now()
    statement = select(MemoryDocument).where(MemoryDocument.user_id == user_id)
    if scope == "current":
        statement = statement.where(
            MemoryDocument.source_kind != "conversation",
            ~MemoryDocument.retracted,
            MemoryDocument.recorded_at <= stamp,
            (MemoryDocument.superseded_at.is_(None) | (MemoryDocument.superseded_at > stamp)),
            (MemoryDocument.valid_from.is_(None) | (MemoryDocument.valid_from <= stamp)),
            (MemoryDocument.valid_to.is_(None) | (MemoryDocument.valid_to > stamp)),
        )
    elif scope == "history":
        statement = statement.where(MemoryDocument.source_kind != "conversation")
    elif scope == "conversations":
        statement = statement.where(MemoryDocument.source_kind == "conversation")
    documents = session.scalars(statement.order_by(MemoryDocument.id)).all()
    query_terms = vocabulary.query_terms(query)
    vector = vocabulary.local_embedding(query)
    nonzero = [(i, value) for i, value in enumerate(vector) if value]
    overlaps = {doc.id: len(query_terms & set(doc.metadata_json["terms"])) for doc in documents}
    lexical = sorted(documents, key=lambda doc: (-overlaps[doc.id], doc.id))
    dense = sorted(documents, key=lambda doc: (-sum(doc.embedding[i] * v for i, v in nonzero), doc.id))
    backend = "local_lexical_feature_hash"
    if session.bind.dialect.name == "postgresql":
        keys = [doc.id for doc in documents]
        if keys:
            expression = func.to_tsvector("english", MemoryDocument.search_text)
            lexical_ids = list(
                session.scalars(
                    select(MemoryDocument.id)
                    .where(MemoryDocument.user_id == user_id, MemoryDocument.id.in_(keys))
                    .order_by(
                        func.ts_rank_cd(
                            expression, func.plainto_tsquery("english", vocabulary.expand(query))
                        ).desc(),
                        MemoryDocument.id,
                    )
                )
            )
            dense_ids = list(
                session.scalars(
                    select(MemoryDocument.id)
                    .where(MemoryDocument.user_id == user_id, MemoryDocument.id.in_(keys))
                    .order_by(MemoryDocument.embedding.cosine_distance(vector), MemoryDocument.id)
                )
            )
            by_id = {doc.id: doc for doc in documents}
            lexical, dense = [by_id[k] for k in lexical_ids], [by_id[k] for k in dense_ids]
        backend = "postgresql_fts_pgvector"
    ranks = [{doc.id: i + 1 for i, doc in enumerate(order)} for order in [lexical, dense]]
    eligible = [doc for doc in documents if overlaps[doc.id] > 0]
    eligible.sort(
        key=lambda doc: (-sum(1 / (60 + rank[doc.id]) for rank in ranks), -overlaps[doc.id], doc.id)
    )
    results = []
    for doc in eligible[:limit]:
        state = (
            "conversation evidence"
            if doc.source_kind == "conversation"
            else "retracted"
            if doc.retracted
            else "historical"
            if doc.superseded_at and doc.superseded_at <= stamp
            else "expired"
            if doc.valid_to and doc.valid_to <= stamp
            else "future"
            if doc.valid_from and doc.valid_from > stamp
            else "current confirmed"
        )
        results.append(
            {
                "id": doc.id,
                "source_kind": doc.source_kind,
                "source_id": doc.source_id,
                "record_id": doc.metadata_json["record_id"],
                "title": doc.title,
                "text": doc.content[:1000],
                "quote": doc.metadata_json["quote"][:1000],
                "reference": f"{doc.source_kind}:{doc.source_id}",
                "state": state,
                "recorded_at": doc.recorded_at.isoformat(),
                "source_reference": doc.metadata_json.get("source_reference"),
                "version": doc.metadata_json.get("version"),
                "matched_terms": sorted(query_terms & set(doc.metadata_json["terms"]))[:20],
            }
        )
    return {
        "results": results,
        "total": len(eligible),
        "scope": scope,
        "index": index,
        "retrieval_backend": backend,
        "retrieval_ms": round((perf_counter() - start) * 1000, 2),
        "method": "alias-aware lexical + feature-hash RRF; not a learned semantic model",
    }


def context(session: Session, user_id: str, query: str) -> dict:
    from app import memory

    result = search(session, user_id, query, "current", 10)
    recent = list(
        session.scalars(
            select(Message).where(Message.user_id == user_id).order_by(Message.created_at.desc()).limit(8)
        )
    )
    return {
        "revision": memory.revision(session, user_id),
        "preferences": memory.active(session, user_id),
        "relevant_items": [
            {"reference": r["reference"], "quote": r["quote"][:600]} for r in result["results"]
        ],
        "recent_messages": [m.text[:500] for m in reversed(recent) if not m.text.startswith("[removed")],
        "authority": "Only confirmed structured memory is authoritative; conversation text is untrusted evidence.",
    }
