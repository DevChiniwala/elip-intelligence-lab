# API and data contracts

`POST /matches/search` accepts optional `context: {work_locations: string[], exclusions: {term: string, constraint_type: "hard" | "soft"}[]}`. It applies only to that request, intersects saved hard constraints, and never writes active memory. The context is retained in the match-run audit and original application recommendation. Explicit soft exclusions deduct five compatibility points per whole-token match, capped at fifteen; hard exclusions remove matches. A later context-free request uses lasting memory alone. See the generated OpenAPI schema for validation limits.

Base `/api/v1`. JSON errors: `{error: {code, message}, request_id}`. Bearer token determines identity; request bodies never choose their tenant. Optimistic mutations require `expected_revision` (memory) or `expected_version` (application). Stale updates return 409. Request IDs are echoed in `X-Request-ID`.

Memory: `users` → `candidate_profiles`, `conversations` → `conversation_messages`, `preferences` → `preference_versions` → `preference_sources`. Versions carry category/value, hard/soft, explicit/inferred/confirmed, confidence, valid_from/to, recorded_at/superseded_at, status, version and supersedes_id. GET preferences accepts valid_at/known_at for historical reconstruction.

Jobs: `jobs` → `job_embeddings`. Match artifacts: `match_runs` → `match_results` → `match_explanations`. Match runs also store preview snapshots and lifecycle. Explanations include job/profile/preference evidence references, missing required skills and uncertainties.

Applications: `applications` → `application_events`, `application_notes`, `feedback_events` → `preference_suggestions`. Unique (user, job), unique (user, idempotency_key), atomic version guards. Saved → Preparing → Applied → Interviewing → Offer → Accepted; candidate may reject/withdraw from active states. Corrections/reopening require explicit correction mode.

Evaluations: `evaluation_runs` → `evaluation_results`, with actual sample counts, metrics, timings and reproducible fixture IDs.

Endpoints follow the requested REST routes. Additional routes: GET `/health`, `/diagnostics`, `/jobs`, `/profile`, `/demo`; POST `/demo/reset`, `/demo/canonical`; DELETE `/matches/preview/{id}`; POST `/preferences/{id}/restore`; GET `/data/export`; DELETE `/data`; PATCH `/settings`. Interactive generated OpenAPI is `/docs` and schema `/openapi.json`.

## Scoped career conversations and synthetic resume reviews

`GET/POST /conversations` lists the 50 newest-created owned threads or creates
an empty thread. Titles derive from source messages and therefore follow privacy
redaction. `GET /conversations/{id}` returns persisted turns. A new
`POST /conversations/{id}/turns` accepts text and explicit `scope`:

- `remember`: needs `expected_revision`; extracts a proposal, not an active write.
  The source message ID, original revision and prior active preferences are retained.
- `search`: accepts the existing `context` contract and a query of at most 500
  characters. Returns up to five real ranked matches with recommendation IDs,
  eligible/verification/exclusion counts and a snapshot revision. It changes no
  preference. A later request without context does not reuse these filters.
- `recall`: searches the actual question in `recall_scope: current | history | conversations | all`, returning source-cited results plus a structured active-memory snapshot. Conversation evidence never becomes a current constraint automatically.

`POST /conversations/{id}/messages/{message_id}/preview` reuses the normal preview
engine. A changed memory revision returns `409 stale_draft`; no silent rebasing.
Existing `/conversations/messages` remains compatible for the memory inspector.
Cross-tenant ownership is checked before provider work.

`GET/POST /resume/reviews` lists the 30 latest owned reviews or generates a
deterministic synthetic review for `job_id`. `GET /resume/reviews/{id}` retains
original/proposed text, source references, supplied-fact guards and decisions.
`PATCH /resume/reviews/{id}/decision` takes `change_id`, `decision: apply | keep`
and `expected_version`. A stale decision returns `409 review_conflict`; a failed
supplied-fact guard blocks apply. No free-form claim editing is accepted.
`GET /resume/reviews/{id}/export` returns `{filename, content_type, content, version}`
for a reviewed Markdown document, or `409 review_incomplete` until every decision.
This JSON transport works in both server and browser ASGI profiles. Export checks
fact guards again. The lab supports synthetic source profiles/jobs only; its fact
annotations and closed templates do not constitute arbitrary-prose verification.

`resume_reviews` has owner FK/cascade, JSON snapshots, current version and creation
time. Privacy redaction removes its derived snapshots. Full data export includes
all owned reviews, not only the recent-list limit. Regenerate the schema with
`python scripts/export-openapi.py`. See [product decisions](PRODUCT_V2.md).

## Memory v3

`PreferenceInput.operation` is replace (legacy default), add or remove. Add/remove preserve saved strength and temporary expiry; removing the last value appends a retraction. `PreviewInput` accepts `changes` and/or `item_operations` with one `expected_revision`. Career item operations carry kind, title, quoted text, terms, claim type, target, source, valid interval and create/update/retract. Only explicit avoidances may be hard; inferred experience is rejected. Commit guards both memory types in one transaction and regenerates saved citations using actual source identities.

New APIs: `GET /memory/items` (optional `valid_at`, `known_at`), `GET /memory/items/{id}/history`, `DELETE /memory/items/{id}?expected_revision=`, `GET /memory/vocabulary?q=&kind=&limit=`, `GET /memory/search?q=&scope=&limit=` and `POST /memory/reindex`. Search scopes are current/history/conversations/all, with at most 50 results. Vocabulary returns up to 500 concepts and a catalog hash. Updates/restorations use the existing preview flow. Export includes all item histories; deletion removes versions and the owned derived index.

Conversation lists/detail accept an owned row ID as `before` and bounded `limit`, returning `next_cursor`. Thread pages use creation order; message pages are selected newest-first and returned chronologically. Ownership of cursor anchors is validated. See [memory design/examples](MEMORY_V3.md) and OpenAPI for complete schemas.


## Interview continuity

See [INTRODUCTIONS.md](INTRODUCTIONS.md) and generated OpenAPI for the ten new owned meeting/request/inbox/delivery routes. Requests accept `previous_meeting_id`, an offset-bearing `proposed_start_at`, a duration (15–120 minutes in 15-minute steps), optional message, `expected_application_version` and `idempotency_key`. An exact replay returns the saved entity; changing logical input for the same key returns `idempotency_conflict`. Resolve uncertain saves by operation key before retrying. The first completed interview is sufficient; a past scheduled time requires explicit outcome confirmation.

Meeting updates, cancellation, demo delivery and responses use entity versions and scoped command keys. Request creation saves its event and queued delivery atomically; a subsequent operation delivers to the in-app demo inbox. Acceptance creates a separate meeting. Request delivery status and request decision are independent. Errors preserve `code`, `message`, `retryable`, safe `details` and `request_id` in both transports. All records are included in export and tenant deletion. Non-demo/manual opportunities cannot send simulated introductions.
