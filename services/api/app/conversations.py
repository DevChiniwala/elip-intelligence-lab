"""Explicitly scoped career conversations; replies describe actual domain results."""

from time import perf_counter

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app import agents, matching, memory, memory_search
from app.db import owned, uid
from app.errors import DomainError
from app.models import Conversation, MatchRun, Message
from app.schemas import CareerItemInput, ConversationTurnInput, PreferenceInput, PreviewInput


def create(session: Session, user_id: str) -> dict:
    row = Conversation(user_id=user_id)
    session.add(row)
    session.flush()
    return {"id": row.id, "title": "New career conversation", "created_at": row.created_at.isoformat()}


def recent(session: Session, user_id: str, before: str | None = None, limit: int = 50) -> list[dict]:
    result = []
    statement = (
        select(Conversation)
        .where(Conversation.user_id == user_id)
        .order_by(Conversation.created_at.desc(), Conversation.id.desc())
    )
    if before:
        anchor = owned(session, Conversation, before, user_id)
        statement = statement.where(
            (Conversation.created_at < anchor.created_at)
            | ((Conversation.created_at == anchor.created_at) & (Conversation.id < anchor.id))
        )
    for thread in session.scalars(statement.limit(limit)):
        first = session.scalar(
            select(Message.text)
            .where(Message.conversation_id == thread.id)
            .order_by(Message.created_at, Message.id)
            .limit(1)
        )
        count, updated = session.execute(
            select(func.count(Message.id), func.max(Message.created_at)).where(
                Message.conversation_id == thread.id
            )
        ).one()
        result.append(
            {
                "id": thread.id,
                "title": first[:68] if first else "New career conversation",
                "message_count": count,
                "created_at": thread.created_at.isoformat(),
                "updated_at": (updated or thread.created_at).isoformat(),
            }
        )
    return result


def serialize_message(session: Session, row: Message, revision: int) -> dict:
    data = dict(row.extraction)
    if data.get("scope") == "remember" and (data.get("preferences") or data.get("items")):
        run = session.get(MatchRun, data.get("preview_id")) if data.get("preview_id") else None
        data["draft_status"] = (
            "committed"
            if run and run.status == "committed"
            else "stale"
            if data.get("base_revision") != revision
            else run.status
            if run
            else "draft"
        )
    return {"id": row.id, "text": row.text, "created_at": row.created_at.isoformat(), **data}


def detail(
    session: Session, user_id: str, conversation_id: str, before: str | None = None, limit: int = 100
) -> dict:
    thread = owned(session, Conversation, conversation_id, user_id)
    revision = memory.revision(session, user_id)
    statement = select(Message).where(Message.conversation_id == thread.id, Message.user_id == user_id)
    if before:
        anchor = owned(session, Message, before, user_id)
        if anchor.conversation_id != thread.id:
            raise DomainError(404, "not_found", "Message not found in this conversation.")
        statement = statement.where(
            (Message.created_at < anchor.created_at)
            | ((Message.created_at == anchor.created_at) & (Message.id < anchor.id))
        )
    rows = list(
        session.scalars(statement.order_by(Message.created_at.desc(), Message.id.desc()).limit(limit + 1))
    )
    has_more = len(rows) > limit
    rows = rows[:limit]
    return {
        "id": thread.id,
        "created_at": thread.created_at.isoformat(),
        "revision": revision,
        "messages": [serialize_message(session, row, revision) for row in reversed(rows)],
        "next_cursor": rows[-1].id if has_more else None,
    }


async def turn(session: Session, user_id: str, conversation_id: str, body: ConversationTurnInput) -> dict:
    started = perf_counter()
    owned(session, Conversation, conversation_id, user_id)
    revision = memory.revision(session, user_id)
    message_id = uid()
    data = {"scope": body.scope, "base_revision": revision, "persisted_preferences": False}
    if body.scope == "remember":
        if body.expected_revision != revision:
            raise DomainError(409, "memory_conflict", "Memory changed. Refresh before proposing this update.")
        data["prior_preferences"] = memory.active(session, user_id)
        extraction = await agents.provider().extract(
            body.text, memory_search.context(session, user_id, body.text)
        )
        data.update(extraction.model_dump(mode="json"))
        for preference in [*data["preferences"], *data["items"]]:
            preference["source_reference"] = f"message:{message_id}"
        data["assistant_text"] = extraction.clarification or (
            f"I found {len(extraction.preferences)} preference changes and {len(extraction.items)} career items. Review the impact before saving. "
            "Your active memory is unchanged."
        )
    elif body.scope == "search":
        result = matching.search(session, user_id, body.text, limit=5, context=body.context)
        data.update(
            {
                "mode": "deterministic_ranked_search",
                "assistant_text": (
                    f"Showing {len(result['results'])} of {result['eligible_count']} eligible synthetic opportunities "
                    f"using memory revision {revision}. This search does not change career memory."
                ),
                "matches": {
                    key: result[key]
                    for key in [
                        "results",
                        "run_id",
                        "revision",
                        "eligible_count",
                        "search_context",
                        "retrieval_backend",
                    ]
                },
                "verification_count": len(result["needs_verification"]),
                "excluded_count": len(result["excluded"]),
            }
        )
    else:
        preferences = memory.active(session, user_id)
        recalled = memory_search.search(session, user_id, body.text, body.recall_scope)
        data.update(
            {
                "mode": "structured_memory_recall",
                "assistant_text": (
                    f"Found {recalled['total']} relevant sources in {body.recall_scope} memory at revision {revision}. "
                    "Quotations below are source evidence. Historical records and conversations are not current constraints."
                ),
                "remembered_preferences": preferences,
                "memory_results": recalled,
            }
        )
    data["processing_ms"] = round((perf_counter() - started) * 1000, 2)
    row = Message(
        id=message_id, conversation_id=conversation_id, user_id=user_id, text=body.text, extraction=data
    )
    session.add(row)
    session.flush()
    return serialize_message(session, row, revision)


def preview_draft(session: Session, user_id: str, conversation_id: str, message_id: str) -> dict:
    owned(session, Conversation, conversation_id, user_id)
    row = owned(session, Message, message_id, user_id)
    if row.conversation_id != conversation_id:
        raise DomainError(404, "not_found", "This message was not found in this conversation.")
    data = dict(row.extraction)
    if (
        data.get("scope") != "remember"
        or not (data.get("preferences") or data.get("items"))
        or data.get("clarification")
    ):
        raise DomainError(409, "not_a_draft", "This message has no confirmed interpretation to preview.")
    if data.get("base_revision") != memory.revision(session, user_id):
        raise DomainError(
            409, "stale_draft", "Memory changed since this draft. Send a new update before previewing."
        )
    result = matching.preview(
        session,
        user_id,
        PreviewInput(
            changes=[PreferenceInput.model_validate(p) for p in data["preferences"]],
            item_operations=[CareerItemInput.model_validate(item) for item in data.get("items", [])],
            expected_revision=data["base_revision"],
        ),
    )
    row.extraction = {**data, "preview_id": result["id"]}
    session.flush()
    return result
