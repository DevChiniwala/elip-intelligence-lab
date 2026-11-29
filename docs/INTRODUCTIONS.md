# Interview continuity and follow-up introductions

This original prototype addresses the workflow in user-reported **INTRO-05**. It does not reveal Elip's implementation or independently reproduce the report. The source report records three failed attempts as supplied by the user; exact error text, occurrence time, backend save state and root cause remain unknown. The earlier 54-case audit and PDF stay frozen.

## Walkthrough

Load the canonical scenario in Settings, open Application Tracker, choose Table view and open the Interviewing Applied AI opportunity. It contains **one** past synthetic interview whose outcome is unconfirmed. Mark it completed, then request a follow-up. No second previous interview is required.

Choose a proposed local time, duration and optional message. The confirmation form shows the browser's time zone and the exact UTC instant. Request creation saves a separate record before delivery. A delivered request appears in the labelled demo hiring-team inbox; accept it to create a new scheduled meeting. The first interview remains completed in history. After the new meeting concludes and its outcome is confirmed, another follow-up is allowed.

Optional Demo delivery controls can simulate a temporary failure. The request stays saved; Retry delivery reuses it. An uncertain request response retains its original operation in this tab's session storage. Check saved request reconciles it by operation key; Retry same request preserves that key. Clearing a local draft does not cancel a persisted request. A pending request or upcoming meeting is displayed instead of silently creating another.

The hiring-team inbox is an in-app simulation for synthetic demo opportunities. No email, employer message, calendar invitation or actual introduction is sent. Manual opportunities retain the existing reminder/date/note controls. No meeting response automatically changes career memory, preference strength or application stage.

![Actual synthetic app: completed first interview, saved follow-up and delivery recovery](screenshots/follow-up.png)

## State and transaction design

```mermaid
sequenceDiagram
  participant Candidate
  participant API
  participant DB
  participant Inbox as Demo hiring-team inbox
  Candidate->>API: Confirm previous interview outcome
  API->>DB: Version-checked outcome + append event
  Candidate->>API: Follow-up + original idempotency key
  API->>DB: Transaction: request + event + queued delivery
  DB-->>API: Commit
  API-->>Candidate: Saved; delivery pending
  Candidate->>API: Process delivery in a later request
  API->>DB: Commit delivered inbox projection or failed attempt
  DB-->>Inbox: Delivered requests are now visible
  Inbox->>API: Simulated accept/decline + version + key
  API->>DB: Transaction: response + separate meeting + history
  API-->>Candidate: Current request and meeting status
```

`interview_meetings` keeps each round, parent meeting, UTC schedule, outcome, source and version. Its statuses are scheduled/completed/cancelled/no-show. A passed end time is a derived “confirmation required” state, never automatic evidence that the interview occurred. Completion/no-show cannot be recorded before the end time; cancellation is explicit. An active scheduled meeting blocks another meeting request until closed.

`introduction_requests` links the earlier meeting and any newly accepted meeting. Its statuses are pending/accepted/declined/cancelled. A partial unique index permits one pending request per user/application, while preserving any number of terminal historical requests. It does not impose lifetime candidate–role uniqueness. Application and entity version guards prevent stale/concurrent actions. Requests require an active, non-archived Applied/Interviewing/Offer synthetic demo opportunity.

`introduction_events` appends actor/source, from/to state, time, entity version, command key and payload fingerprint. A repeated key with the same logical input returns the saved entity; different input conflicts. Expected versions are excluded from the logical payload fingerprint so a replay remains safe after refresh. Application events also record the operation without pretending the application changed stages.

`notification_deliveries` is a transactional outbox with queued/delivered/failed/cancelled states and attempt history. Request creation and queued delivery commit atomically. The separate delivery operation serializes against application/cancellation changes and updates an owned in-app inbox projection. A request must be delivered before a simulated hiring-team response. Acceptance persists the response and a new meeting atomically; a failed transaction rolls everything back. A real external adapter would additionally need provider idempotency, delivery acknowledgement, scheduling and retention controls; none is claimed here.

## API contract

All endpoints are under `/api/v1`, enforce tenant ownership, and validate child records against their application.

| API | Behavior |
|---|---|
| `GET /applications/{id}/follow-ups` | Meetings, requests, eligibility and recent events; request pages use `before`/`limit` |
| `POST /applications/{id}/meetings` | Record an interview with an offset-bearing start, duration, outcome, application version and command key |
| `PATCH /applications/{id}/meetings/{meeting_id}` | Confirm outcome using meeting version and command key |
| `POST /applications/{id}/follow-up-requests` | Earlier meeting ID, proposed time, duration, optional message, application version and command key |
| `GET /applications/{id}/follow-up-requests/by-key/{key}` | Reconcile an uncertain save before retrying |
| `GET /follow-up-requests/{id}` | Current saved request, delivery and complete request event history |
| `POST /follow-up-requests/{id}/cancel` | Explicit, versioned cancellation; history remains |
| `GET /demo/follow-up-inbox` | Only owned, delivered synthetic requests; no real employer access |
| `POST /demo/follow-up-requests/{id}/delivery` | Deliver/retry in the demo adapter; optional simulated temporary failure |
| `POST /demo/follow-up-requests/{id}/respond` | Simulated accept/decline using request version and key |

Durations default to 30 minutes, with 15-minute steps from 15 to 120. Proposed times must be future, offset-bearing ISO timestamps; the server stores UTC and returns `Z`. Browser-local nonexistent daylight-saving times are rejected by round-trip validation. Ambiguous local times use the browser-selected offset shown as an exact UTC instant before submission; this is not a full calendar scheduling engine.

Structured errors retain `code`, `message`, `retryable`, safe `details` and `request_id` in both server and browser transports. Examples include `outcome_unconfirmed`, `pending_request_exists`, `application_inactive`, `proposed_time_elapsed`, `request_conflict` and `idempotency_conflict`. A failed UI response does not establish that the backend failed to save: reconciliation uses the original key, then the pending-request projection. A failed delivery retries delivery, never request creation.

Export includes every owned meeting/request/event and delivery state. Tenant deletion cascades through all four tables. Local recovery drafts are cleared on full data deletion or demo reset. Input messages render as text; logs contain route/status/timing, not interview messages or candidate details.

## Verification and limits

The backend tests cover the first interview, subsequent rounds, unknown outcomes, duplicate/uncertain saves, payload-key conflicts, concurrent submissions, failed delivery, stale versions, acceptance, rollback, ownership, privacy and offset handling. Frontend tests exercise the real backend and device-local Python/SQLite edition, including delivery recovery and response loss after a successful commit. Evaluation Lab executes eight synthetic domain probes in a rolled-back savepoint. These are prototype regressions, not Elip quality measurements.

Existing installations run `alembic upgrade head`; Pages applies migration `0004` on initialization. The migration adds tables without rewriting prior application, memory or research data. Reload the canonical scenario to obtain its new synthetic interview fixture; ordinary startup does not invent past meetings for existing applications. The demo inbox is capped at its latest 100 delivered requests, application events show the latest 100 interview events, and full export retains the complete history. There is no background delivery service or external provider SLA.


## Publication verification

Source `2b9ade254da763ab9baef241ef068d862e78ce69` passed 169 backend tests per database (93.67% SQLite / 94.12% PostgreSQL statement coverage), 15 server browser tests, eight frontend unit tests, 16 offline audit checks per database job and all eight follow-up probes on both profiles. Lint, types, OpenAPI regeneration, production build, migrations and Docker smoke passed in [Quality CI](https://github.com/DevChiniwala/elip-intelligence-lab/actions/runs/46283682237). [Pages](https://github.com/DevChiniwala/elip-intelligence-lab/actions/runs/46283682480) passed all four workflows and deployed. Three public workflows passed initially, including follow-up acceptance and reload persistence; the memory workflow hit JavaScript connection resets before initialization, then passed on a targeted rerun of the unchanged deployment. [Exact receipt](introductions-verification.json).

The first CI attempt caught script import ordering and cancelled the second database job; it is recorded as failed, then fixed and fully rerun. No external employer, calendar or vendor-account test was performed. The earlier audit totals and frozen PDF are unchanged.
