from datetime import datetime
from typing import Literal

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, PrivateAttr, model_validator

Category = Literal[
    "preferred_roles",
    "responsibilities",
    "technical_interests",
    "compensation",
    "employment_type",
    "work_location",
    "company_stage",
    "industry",
    "work_authorization",
    "dealbreakers",
    "aspirations",
]
Stage = Literal["saved", "preparing", "applied", "interviewing", "offer", "accepted", "rejected", "withdrawn"]


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid")


class PreferenceInput(Input):
    category: Category
    value: list[str] = Field(min_length=1, max_length=15)
    constraint_type: Literal["hard", "soft"] = "soft"
    confidence: float = Field(default=1, ge=0, le=1)
    source_type: Literal["explicit_statement", "inferred", "user_confirmed"] = "explicit_statement"
    source_text: str = Field(min_length=1, max_length=4000)
    source_reference: str | None = Field(default=None, max_length=100)
    valid_from: datetime | None = None
    valid_to: datetime | None = None
    operation: Literal["replace", "add", "remove"] = "replace"

    @model_validator(mode="after")
    def validate_preference(self):
        from app.vocabulary import normalize

        self.value = list(dict.fromkeys(v.strip().lower() for v in self.value))
        kind = {
            "work_location": "location",
            "preferred_roles": "role",
            "technical_interests": "skill",
            "responsibilities": "responsibility",
        }.get(self.category)
        if kind:
            self.value = list(dict.fromkeys(normalize(v, kind) for v in self.value))
        if any(not v or len(v) > 150 for v in self.value):
            raise ValueError("Preference values must contain 1–150 characters.")
        if self.source_type == "inferred" and self.constraint_type == "hard":
            raise ValueError("Inferred preferences cannot be hard constraints.")
        if self.valid_to and self.valid_from and self.valid_to <= self.valid_from:
            raise ValueError("valid_to must be after valid_from.")
        if self.category == "compensation" and (len(self.value) != 1 or not self.value[0].isdigit()):
            raise ValueError("Compensation is one annual INR minimum integer.")
        return self


class MemoryChange(Input):
    changes: list[PreferenceInput] = Field(min_length=1, max_length=15)
    expected_revision: int = Field(ge=0)


class MessageInput(Input):
    text: str = Field(min_length=1, max_length=4000)
    conversation_id: str | None = None


class Extraction(Input):
    _token_usage: dict = PrivateAttr(default_factory=dict)
    preferences: list[PreferenceInput] = Field(default_factory=list, max_length=15)
    clarification: str | None = None
    mode: str = "deterministic_demo"
    items: list["CareerItemInput"] = Field(default_factory=list, max_length=20)
    issues: list[str] = Field(default_factory=list, max_length=20)


class SearchExclusion(Input):
    term: str = Field(min_length=1, max_length=80)
    constraint_type: Literal["hard", "soft"] = "soft"

    @model_validator(mode="after")
    def normalize_term(self):
        import re

        self.term = " ".join(self.term.lower().split())
        if not re.search(r"[a-z0-9]", self.term):
            raise ValueError("Use at least one English keyword for this lexical demo.")
        return self


class SearchContext(Input):
    work_locations: list[str] = Field(default_factory=list, max_length=10)
    exclusions: list[SearchExclusion] = Field(default_factory=list, max_length=10)

    @model_validator(mode="after")
    def normalize_locations(self):
        self.work_locations = list(dict.fromkeys(v.strip().lower() for v in self.work_locations))
        if any(not v or len(v) > 100 for v in self.work_locations):
            raise ValueError("Search locations must contain 1–100 characters.")
        if len({item.term for item in self.exclusions}) != len(self.exclusions):
            raise ValueError("Each negative search term must be unique.")
        return self


class SearchInput(Input):
    query: str = Field(default="Applied AI agent infrastructure python", max_length=500)
    limit: int = Field(default=30, ge=1, le=240)
    context: SearchContext = Field(default_factory=SearchContext)


class ConversationTurnInput(Input):
    text: str = Field(min_length=1, max_length=4000)
    scope: Literal["remember", "search", "recall"]
    expected_revision: int | None = Field(default=None, ge=0)
    context: SearchContext = Field(default_factory=SearchContext)
    recall_scope: Literal["current", "history", "conversations", "all"] = "current"

    @model_validator(mode="after")
    def scope_contract(self):
        if not self.text.strip():
            raise ValueError("Write a message before sending it.")
        if self.scope == "remember" and self.expected_revision is None:
            raise ValueError("Memory drafts need the current revision.")
        if self.scope != "search" and (self.context.work_locations or self.context.exclusions):
            raise ValueError("Search context belongs to a search turn only.")
        if self.scope == "search" and len(self.text) > 500:
            raise ValueError("Search queries support at most 500 characters.")
        return self


class ResumeReviewInput(Input):
    job_id: str = Field(min_length=1, max_length=36)


class ResumeDecisionInput(Input):
    change_id: Literal["summary", "skills", "benchmark"]
    decision: Literal["apply", "keep"]
    expected_version: int = Field(ge=1)


class CareerItemInput(Input):
    id: str | None = None
    kind: Literal[
        "skill", "project", "experience", "achievement", "education", "goal", "context", "avoidance"
    ]
    title: str = Field(min_length=1, max_length=150)
    text: str = Field(min_length=1, max_length=4000)
    terms: list[str] = Field(default_factory=list, max_length=30)
    claim_type: Literal["experienced", "learning", "interest", "aspiration", "context"] = "context"
    constraint_type: Literal["hard", "soft"] = "soft"
    target: Literal["role", "skill", "industry", "keyword"] = "keyword"
    source_type: Literal["explicit_statement", "inferred", "user_confirmed"] = "explicit_statement"
    source_text: str = Field(min_length=1, max_length=4000)
    source_reference: str | None = Field(default=None, max_length=100)
    valid_from: datetime | None = None
    valid_to: datetime | None = None
    operation: Literal["create", "update", "retract"] = "create"

    @model_validator(mode="after")
    def item_rules(self):
        if not self.title.strip() or not self.text.strip():
            raise ValueError("A memory item needs meaningful text and title.")
        if self.operation != "create" and not self.id:
            raise ValueError("Updates and retractions require an item ID.")
        if self.source_type == "inferred" and (
            self.constraint_type == "hard" or self.claim_type == "experienced"
        ):
            raise ValueError("Inferences cannot create hard constraints or experienced skills.")
        if self.kind != "avoidance" and self.constraint_type == "hard":
            raise ValueError("Only explicit avoidances can be hard career items.")
        if self.kind == "avoidance" and not self.terms:
            raise ValueError("An avoidance needs at least one target term.")
        if self.valid_from and self.valid_to and self.valid_to <= self.valid_from:
            raise ValueError("Expiration must follow start time.")
        self.terms = list(dict.fromkeys(t.strip().lower() for t in self.terms if t.strip()))
        if any(len(t) > 150 for t in self.terms):
            raise ValueError("Terms support at most 150 characters.")
        return self


class PreviewInput(Input):
    changes: list[PreferenceInput] = Field(default_factory=list, max_length=15)
    item_operations: list[CareerItemInput] = Field(default_factory=list, max_length=20)
    expected_revision: int = Field(ge=0)
    query: str = Field(default="Applied AI agent infrastructure python", max_length=500)
    suggestion_id: str | None = None

    @model_validator(mode="after")
    def has_changes(self):
        if not self.changes and not self.item_operations:
            raise ValueError("Provide a preference or career item change.")
        return self


Extraction.model_rebuild()


class RevisionInput(Input):
    expected_revision: int = Field(ge=0)


class RestoreInput(RevisionInput):
    version_id: str


class ApplicationInput(Input):
    job_id: str | None = None
    match_result_id: str | None = None
    title: str = Field(default="", max_length=150)
    company: str = Field(default="", max_length=150)
    description: str = Field(default="", max_length=4000)

    @model_validator(mode="after")
    def manual_fields(self):
        if not self.job_id and (not self.title.strip() or not self.company.strip()):
            raise ValueError("Manual opportunities need a title and company.")
        return self


class TransitionInput(Input):
    new_status: Stage
    expected_version: int = Field(ge=1)
    idempotency_key: str = Field(min_length=8, max_length=100)
    correction: bool = False
    reason: str | None = Field(default=None, max_length=100)
    actor: Literal["candidate", "employer", "unknown"] = "unknown"


class ApplicationPatch(Input):
    expected_version: int = Field(ge=1)
    follow_up: str | None = Field(default=None, max_length=40)
    deadline: str | None = Field(default=None, max_length=40)
    resume_version: str | None = Field(default=None, max_length=100)
    archived: bool | None = None
    note: str | None = Field(default=None, max_length=4000)
    note_kind: Literal["note", "interview"] = "note"


class FeedbackInput(Input):
    application_id: str
    actor: Literal["candidate", "employer", "temporary", "unknown"]
    reason: Literal[
        "compensation_too_low",
        "wrong_location",
        "too_much_frontend",
        "insufficient_depth",
        "wrong_company_stage",
        "seniority_mismatch",
        "no_longer_interested",
        "job_expired",
        "employer_rejected",
        "other",
    ]
    durable: bool = False


class DismissInput(Input):
    do_not_suggest: bool = False


class ConfirmInput(Input):
    preview_id: str


class SettingsInput(Input):
    implicit_ranking: bool


class IntroductionCommand(Input):
    idempotency_key: str = Field(min_length=8, max_length=100)


class MeetingInput(IntroductionCommand):
    starts_at: AwareDatetime
    duration_minutes: int = Field(default=30, ge=15, le=120, multiple_of=15)
    status: Literal["scheduled", "completed", "cancelled", "no_show"] = "scheduled"
    expected_application_version: int = Field(ge=1)


class MeetingOutcomeInput(IntroductionCommand):
    status: Literal["completed", "cancelled", "no_show"]
    expected_version: int = Field(ge=1)


class FollowUpInput(IntroductionCommand):
    previous_meeting_id: str = Field(min_length=1, max_length=36)
    proposed_start_at: AwareDatetime
    duration_minutes: int = Field(default=30, ge=15, le=120, multiple_of=15)
    message: str = Field(default="", max_length=1000)
    expected_application_version: int = Field(ge=1)


class IntroductionVersionCommand(IntroductionCommand):
    expected_version: int = Field(ge=1)


class IntroductionResponseInput(IntroductionVersionCommand):
    decision: Literal["accepted", "declined"]
    reason: str | None = Field(default=None, max_length=1000)


class DeliveryInput(IntroductionVersionCommand):
    outcome: Literal["success", "temporary_failure"] = "success"
