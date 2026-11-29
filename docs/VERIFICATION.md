# Executed verification

2026-11-28 · Windows · Python 3.12.7 · Node 25.9.0 · Next.js 16.4.6. Work, caches and temporary files stayed under D:\OpenSource. An initial disk-space failure was resolved with user-authorized package-manager cache cleanup; interrupted files and installs were restored before testing.

| Check | Executed result |
|---|---|
| Persistent SQLite backend | **70 passed**, **94.28% statement coverage**, 11.61 seconds |
| Ruff | Passed; formatted and linted app, tests and migrations |
| Alembic | Fresh upgrade → downgrade → re-upgrade passed; regression test included |
| TypeScript strict check | Passed |
| ESLint | Passed with no warnings |
| Vitest | **2 passed** |
| Production Next.js build | Passed; standalone server/static assets prepared |
| Playwright against production build | **5 passed**, 20.7 seconds |
| Accessibility | Axe WCAG 2 A/AA + 2.1 AA rules found no violations on seven main routes |
| Mobile | 390×844 navigation, keyboard focus and no document-width overflow passed |
| Optimistic rollback | Injected 409 stage failure restored the stored application state |
| Canonical user workflow | Extraction → preview → commit → reload → save → stages/notes → feedback preview/confirm → evaluation passed |
| Evaluation artifact | Executed and persisted; see evals/latest.json |
| Screenshots | Captured from the real production app at desktop and mobile sizes |

The backend retains one upstream Starlette/httpx deprecation warning. No passing claim is made for a paid LLM benchmark or manual screen-reader testing.

CI exposed commit-before-response timing and Docker startup retry issues during implementation. Both were fixed, including an ASGI response-boundary regression test. [The published implementation CI run](https://github.com/DevChiniwala/elip-intelligence-lab/actions/runs/46163269175) passed all four jobs on commit `02605a0c90b138d03db85f15f8c67003a10a52ec`:

- SQLite: **70 passed**, **94.28% coverage**, 8.51 seconds.
- PostgreSQL: **70 passed**, **94.03% coverage**, 11.92 seconds.
- Web: lint, strict types, production build, **2 unit tests** and **5 browser tests** passed (browser suite: 24.3 seconds).
- Docker Compose: fresh images, PostgreSQL/pgvector migrations and the complete HTTP workflow passed; the preview unlocked **31** synthetic jobs and the response reported `postgresql_fts_pgvector` retrieval.

The machine-readable receipt is [ci-verification.json](ci-verification.json). Ranking evaluation freezes its fixture clock to prevent freshness drift on later dates. A subsequent documentation-only commit records this receipt without rerunning unchanged implementation tests.

## Public GitHub Pages edition

[The Pages workflow](https://github.com/DevChiniwala/elip-intelligence-lab/actions/runs/46163269212) built, browser-tested and successfully deployed the same source commit. The live [deployment metadata](https://devchiniwala.github.io/elip-intelligence-lab/deployment.json) identifies that commit.

The Pages Playwright workflow was then executed against **https://devchiniwala.github.io/elip-intelligence-lab/**: **1 passed, 38.7 seconds**. It exercised Python initialization, a real preference preview/commit, SQLite persistence after reload, saving a job, application transitions, feedback preview/confirmation, executed evaluation and JSON export. It asserted that no HTTP API server requests were made. The same domain services ran inside the browser; this is not evidence of a hosted PostgreSQL API.

All seven public routes also passed direct navigation with no page errors or HTTP error responses. Mobile navigation at 390×844 had no document-width overflow. [Desktop](screenshots/live-pages.png) and [mobile](screenshots/live-pages-mobile.png) screenshots were captured from the public site. The deployment and live-test receipt is [pages-deployment.json](pages-deployment.json).

The test corpus and candidate data are fabricated. Evaluation relevance labels are engineer-authored for a single query. These checks establish behavior of this prototype, not real-world hiring performance.


## REA investigation and scoped-search extension

2026-11-28. Implementation commit `62ac75e6d3ed6c8616fe183deff8f3fb9fdcc089`.

- [Quality CI](https://github.com/DevChiniwala/elip-intelligence-lab/actions/runs/46174994695): **85 SQLite tests, 94.61% coverage**; **85 PostgreSQL tests, 94.37% coverage**; **2 unit tests**, **6 browser tests** (23.3s), lint/types/build and Docker Compose smoke passed.
- Final local checks: 85 backend tests, 94.61% SQLite coverage (28.52s); six production browser tests (36.2s), including accessibility and scoped-search isolation.
- [Pages workflow](https://github.com/DevChiniwala/elip-intelligence-lab/actions/runs/46174994746) built, tested and deployed successfully. The updated public-URL workflow passed (1 passed, displayed 1.1m), including backend-acknowledged temporary exclusion and clearing.
- Live temporary-search controls passed desktop and 390×844 checks, no document overflow, page errors or HTTP API calls. Actual [desktop](screenshots/search-context-live.png) and [mobile](screenshots/search-context-mobile-live.png) screenshots were reviewed.
- Public research used actual REA 6.10.1 MCP discovery/inspection plus CDP on fresh exact-origin public pages. No authenticated captures or account information were published.
- At this Nov 28 checkpoint, authenticated trials were unavailable. **Superseded for native access by the Nov 29 supplement below.** The isolated-browser 403 remains a historical access observation.

Current receipts: [research-verification.json](research-verification.json), [ci-verification.json](ci-verification.json), [pages-deployment.json](pages-deployment.json). Earlier sections retain the original deployment checkpoint. This final documentation update changes no implementation.


## Authorized account research supplement

2026-11-29 local time. Native Chrome access worked after user approval. A nine-card incident, a one-card passing follow-up, fixed-cohort scope/pay/negative comparisons and a saved-mode reload were observed. Read-only tracker and resume surfaces were inspected. Original visible settings were restored and reloaded; no applications or resume approvals were submitted. [Sanitized observations and eight reviewed crops](evidence/elip-2026-11-29/README.md).

The offline account-observation replay and image integrity check executed successfully, as did **six audit tests** and the separate synthetic metric fixture. Unknown aggregate quality metrics remain null. This update changes research artifacts and CI audit checks; it changes no deployed application runtime. The implementation tests and deployment receipts above remain tied to their actual source commit.

The first research-update CI attempt caught a Windows CRLF versus Git LF dataset-digest mismatch before backend tests; the second matrix job was cancelled by fail-fast. The replay now normalizes text line endings, with a dedicated regression. Six offline audit tests and fifteen relevant backend tests passed locally. Final CI results are recorded separately after execution.


Final research-release verification on `07aafd2520df79b4bf0e89b263b171a9ae1f8c8d`: [Quality CI](https://github.com/DevChiniwala/elip-intelligence-lab/actions/runs/46188472117) passed all jobs: 85 SQLite tests (94.61%, 13.29s), 85 PostgreSQL tests (94.37%, 8.85s), six offline audit tests per matrix job, two frontend unit tests, six browser tests (26.0s), lint/types/build and Compose smoke. [Pages](https://github.com/DevChiniwala/elip-intelligence-lab/actions/runs/46188472110) built, browser-tested and deployed successfully. The public document subsequently returned HTTP 200. Application runtime was unchanged; the final receipt-only commit is separate from this tested source. [Full receipt](account-research-verification.json).


## Deep memory audit: local checks

2026-11-29. Authorized Playwright observations are recorded in the [54-case ledger](../datasets/research/deep_memory_audit.json), with 39 pass, four overlapping fail, ten inconclusive and one unsupported. Eight exact/redacted crops were visually reviewed. Twelve offline audit tests passed locally, both replay checks passed, and the new scripts passed Ruff. The synthetic scope fixture reuses the existing structured claim validator. These are evidence/fixture checks, not twelve additional vendor experiments or a live semantic model benchmark. The deployed application runtime has not changed. Final CI/deployment receipts are recorded after successful execution.


Final deep-audit release on `d7f5914fe42ff58a037b2068f90235314075300a`: [Quality CI](https://github.com/DevChiniwala/elip-intelligence-lab/actions/runs/46213291931) passed both 85-test database suites (94.61% SQLite / 94.37% PostgreSQL), twelve offline audit tests per matrix job, both observation replays, new-script Ruff, two frontend unit tests, six browser tests and Compose smoke. [Pages](https://github.com/DevChiniwala/elip-intelligence-lab/actions/runs/46213291849) built, browser-tested and deployed successfully. The public app document returned HTTP 200 afterward. This verification covers the unchanged independent prototype and offline fixtures, not additional vendor tests. [Exact receipt and log summaries](deep-audit-verification.json). The receipt-only documentation commit is separate from the tested source.


## Memory-centered conversation and review release

The conversation/review release passed **101 backend tests on both databases** (**95.29% SQLite / 95.43% PostgreSQL coverage**), **nine server browser tests**, **two frontend unit tests** and **two Pages browser workflows**. [Quality CI](https://github.com/DevChiniwala/elip-intelligence-lab/actions/runs/46219245841) and [Pages deployment](https://github.com/DevChiniwala/elip-intelligence-lab/actions/runs/46219245799) passed on `386f596`. The two full workflows then passed against the public URL in 1.1m. [Exact execution receipt](product-v2-verification.json).

The release also passed OpenAPI regeneration/diff checks, both offline audit replays and 12 audit tests per database job. Browser checks cover nine accessible routes, persisted scoped conversations, stale-draft protection, fact-preserving synthetic reviews and actual Markdown download. A CI import-order failure in the first source was fixed before final verification. Earlier failed/cancelled jobs are not counted as passes.


## Memory v3: broader vocabulary and durable career context

2026-11-29. Published implementation `7700a0a4b23c16aaa6df92cb0c3c4814ecf674bf`.

- [Quality CI](https://github.com/DevChiniwala/elip-intelligence-lab/actions/runs/46261404148): 140 tests per database; 93.26% SQLite and 93.79% PostgreSQL statement coverage. Lint, strict types, production build, two frontend unit tests, eleven server browser tests, migration checks, twelve offline audit tests and Docker Compose smoke passed.
- Both CI profiles executed the 1,000-item/5,000-message probe, indexed 6,000 sources, retrieved the specific item and older message, and returned no invented result for an unknown query. Exact timings and five-query limitations are in [the receipt](memory-v3-verification.json).
- [Pages workflow](https://github.com/DevChiniwala/elip-intelligence-lab/actions/runs/46261404077) built, passed all three real Python/SQLite workflows and deployed successfully. Public metadata identifies the implementation commit. All three workflows then passed against https://devchiniwala.github.io/elip-intelligence-lab/, asserting no HTTP API-server calls or failed app-path static requests.
- Local validation included 140 tests with 93.26% SQLite coverage, 11 server-browser workflows and 3 local Pages workflows. The final retirement-restoration edge case was separately checked by 25 focused tests before publication; CI reran the complete published source. The Pages test was corrected to wait for the saved reviewed count, because disabled controls also represent an in-flight write.
- New memory screenshots came from the running synthetic app. Changed text passed credential/private-contact scans; original authenticated captures were not published. The prior PDF remains unchanged (SHA-256 `320b918f59387a3b9096315dcdd9d123b2f3bf2731c146c81f7de2fe95ecfca5`).

The 22 extraction and five cited recall cases are authored regression fixtures, not general-language accuracy or real-world hiring-quality estimates. Four expanded relevance fixtures are reported separately, including weak scores. Default extraction and vectors remain deterministic; no paid-provider benchmark was run. The follow-up receipt commit changes documentation only.


## Follow-up introductions after the first interview

Verified 2026-11-29T16:34:04.839270+00:00; published source `2b9ade254da763ab9baef241ef068d862e78ce69`.

- [Quality CI](https://github.com/DevChiniwala/elip-intelligence-lab/actions/runs/46283682237): 169 backend tests per database; 93.67% SQLite / 94.12% PostgreSQL statement coverage; 16 offline audit tests per profile; eight frontend unit tests; 15 server browser tests; lint, strict types, OpenAPI regeneration, production build, migration tests and Docker Compose smoke passed.
- Both database profiles executed all eight follow-up probes: a passed time needs outcome confirmation, exactly one confirmed interview is sufficient, three retries retain one request, queued delivery stays out of the inbox, delivery retries preserve the request, acceptance creates a separate meeting, the previous interview survives, and career memory/dislike signals stay unchanged.
- [Pages workflow](https://github.com/DevChiniwala/elip-intelligence-lab/actions/runs/46283682480) passed four Python/SQLite browser workflows and deployed successfully. Public metadata identifies this source. The public run passed three workflows, including follow-ups; its memory case failed before initialization with two JavaScript connection resets and a ChunkLoadError. That case passed on a targeted rerun of the unchanged deployment. The four completed workflows asserted no HTTP API-server calls or HTTP error responses for application static requests. The initial failed attempt is retained in the receipt, with network-fault origin unknown.
- Local validation: 169 tests / 93.67% SQLite coverage, 15 server browser tests, eight frontend unit tests, four Pages workflows and 16 offline audit tests. A separate focused run checked recording a first meeting and confirming its outcome. The screenshot in the feature guide shows the actual synthetic app.
- The initial CI failed an import-order check in the new evaluation script; the other database job was cancelled by matrix fail-fast. The corrected source was fully rerun. Failed/cancelled jobs are not counted as passes.
- Changed public text passed credential/private-contact scans. Original authenticated artifacts remain private. The frozen PDF is unchanged (SHA-256 `320b918f59387a3b9096315dcdd9d123b2f3bf2731c146c81f7de2fe95ecfca5`).

[Machine-readable receipt](introductions-verification.json). INTRO-05 remains a user report of three attempts, separate from the frozen 54-case firsthand audit. The hiring-team inbox, notifications and meetings are synthetic; no employer is contacted, and no external delivery guarantee or Elip root-cause claim is made. This final receipt update changes documentation only.
