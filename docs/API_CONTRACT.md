# API and data contracts

Base `/api/v1`. JSON errors: `{error: {code, message}, request_id}`. Bearer token determines identity; request bodies never choose their tenant. Optimistic mutations require `expected_revision` (memory) or `expected_version` (application). Stale updates return 409. Request IDs are echoed in `X-Request-ID`.

Memory: `users` → `candidate_profiles`, `conversations` → `conversation_messages`, `preferences` → `preference_versions` → `preference_sources`. Versions carry category/value, hard/soft, explicit/inferred/confirmed, confidence, valid_from/to, recorded_at/superseded_at, status, version and supersedes_id. GET preferences accepts valid_at/known_at for historical reconstruction.

Jobs: `jobs` → `job_embeddings`. Match artifacts: `match_runs` → `match_results` → `match_explanations`. Match runs also store preview snapshots and lifecycle. Explanations include job/profile/preference evidence references, missing required skills and uncertainties.

Applications: `applications` → `application_events`, `application_notes`, `feedback_events` → `preference_suggestions`. Unique (user, job), unique (user, idempotency_key), atomic version guards. Saved → Preparing → Applied → Interviewing → Offer → Accepted; candidate may reject/withdraw from active states. Corrections/reopening require explicit correction mode.

Evaluations: `evaluation_runs` → `evaluation_results`, with actual sample counts, metrics, timings and reproducible fixture IDs.

Endpoints follow the requested REST routes. Additional routes: GET `/health`, `/diagnostics`, `/jobs`, `/profile`, `/demo`; POST `/demo/reset`, `/demo/canonical`; DELETE `/matches/preview/{id}`; POST `/preferences/{id}/restore`; GET `/data/export`; DELETE `/data`; PATCH `/settings`. Interactive generated OpenAPI is `/docs` and schema `/openapi.json`.
