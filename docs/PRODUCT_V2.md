# Research-informed product iteration

This is original implementation work based on the public audit, not a reconstruction
of Elip's private code. Preserve existing memory, matching and tracker contracts.

## Decisions

- Add Career Chat as a separate route, retaining the existing overview and inspector.
  Conversation messages persist scoped structured responses: proposed memory,
  one-search results, or a point-in-time recall of active memory. Scope is chosen
  explicitly, not inferred by a regex. Demo extraction remains honestly labelled.
- Reuse the existing conversation tables. Derive recent-thread titles from their
  messages so privacy redaction cannot leave a second personal copy in a title.
  Reopening an old draft uses its original memory revision and the existing preview
  engine; stale drafts cannot be silently rebased onto newer preferences.
- Show normalized job fields and their references in both chat and match details.
  Matching and presentation consume the same job object; missing values remain
  unknown. This addresses the class of evidence inconsistency observed in research.
- Add a synthetic Resume Review lab. It deterministically groups existing skills,
  frames a target role and rephrases supplied structured benchmark facts. It never
  adds missing job requirements as candidate skills. Decisions are per change,
  persisted and protected by a revision check. This is not unrestricted LLM resume
  generation or automatic semantic fact extraction. Download reviewed Markdown only
  after all decisions, retaining the original source for every kept change.
- Add one owned relational `resume_reviews` table through Alembic. Tenant deletion
  cascades; preference privacy redaction removes these derived snapshots too.
- Keep PostgreSQL and the SQLite/Pyodide deployment compatible. No new model key,
  PDF service, external applications or messaging authority is introduced.

## Interface additions

`GET/POST /conversations`, `GET /conversations/{id}`, and
`POST /conversations/{id}/turns` expose persisted conversations. A turn specifies
`scope: remember | search | recall`, text, optional search context and the memory
revision for a remember draft. `POST /conversations/{id}/messages/{id}/preview`
creates the same isolated ranking preview used elsewhere. Existing endpoints remain
compatible. Recall and search do not write preferences.

`GET/POST /resume/reviews`, `GET /resume/reviews/{id}`,
`PATCH /resume/reviews/{id}/decision`, and `GET /resume/reviews/{id}/export`
cover generation, read, versioned apply/keep decisions and JSON-wrapped Markdown
export, compatible with the browser ASGI transport. Inputs never accept owner IDs.

## Verification

Exercise reload persistence, scope isolation, stale drafts, real ranking and saved
applications from chat; resume apply/keep/review/export, missing-skill protection,
structured claim guard, concurrent decisions, tenant isolation and privacy erasure.
Add browser journeys and accessibility checks for both routes, then run backend
coverage, web lint/types/tests/build and the Pages runtime test. Publish only after
the work is concrete and reviewable; report actual results and remaining limits.

## Local execution

The final expanded suite passed 101 backend tests at 95.29% SQLite statement
coverage, including upgrade-from-0001 preservation and downgrade/re-upgrade tests.
The production frontend passed types/lint/build, two unit
tests and nine browser tests, including accessibility on all nine routes. The two
Pages workflows passed in 1.1 minutes, using the real browser Python/SQLite runtime
without HTTP API requests; both asserted no failed app-path static requests.

QA found two local verification problems: concurrent browser configurations cleaned
the same artifact directory, and exported segment payloads did not match client
navigation URLs. Both were fixed: isolated output subfolders and exact-content
static aliases. Neither failure is reported as a passing test. Final CI and live verification results are recorded below, separately from this local run.

Resume review is deliberately a finite synthetic fixture. Additional source
benchmark facts are labelled synthetic; it is not a CV parser, general assistant,
semantic factuality model or employer submission system. Pages remains local to a
browser, not a hosted multi-user PostgreSQL service.

## Published verification

The conversation/review release passed **101 backend tests on both databases** (**95.29% SQLite / 95.43% PostgreSQL coverage**), **nine server browser tests**, **two frontend unit tests** and **two Pages browser workflows**. [Quality CI](https://github.com/DevChiniwala/elip-intelligence-lab/actions/runs/46219245841) and [Pages deployment](https://github.com/DevChiniwala/elip-intelligence-lab/actions/runs/46219245799) passed on `386f596`. The two full workflows then passed against the public URL in 1.1m. [Exact execution receipt](product-v2-verification.json).

The tested/deployed source is `386f59652cdebb1bb10d7ba82609ce85fb99e4ad`. A subsequent documentation-only commit records these receipts; it does not change the runtime.
