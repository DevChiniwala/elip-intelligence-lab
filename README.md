# Elip Intelligence Lab

**A career that evolves with you. Intelligence you can inspect.**

[![Quality](https://github.com/DevChiniwala/elip-intelligence-lab/actions/workflows/ci.yml/badge.svg)](https://github.com/DevChiniwala/elip-intelligence-lab/actions/workflows/ci.yml)
[![GitHub Pages](https://github.com/DevChiniwala/elip-intelligence-lab/actions/workflows/pages.yml/badge.svg)](https://github.com/DevChiniwala/elip-intelligence-lab/actions/workflows/pages.yml)

An open-source proof of concept for temporal career memory, match impact previews, application tracking and consent-based feedback learning. Every significant action uses a real FastAPI backend and persisted relational state. No paid API key is needed.

**Follow-ups after the first interview:** confirm or record the earlier interview, save a separate follow-up request, recover an uncertain save, retry notification delivery, and accept/decline through a labelled demo hiring-team inbox. Acceptance creates another meeting while preserving history. No real employer is contacted. [Workflow, API and transaction design](docs/INTRODUCTIONS.md). The motivating `INTRO-05` audit entry is **user-reported**, with unverified backend hypotheses; the earlier firsthand audit totals stay unchanged.

**Memory v3:** 467 curated concepts across 40 role families, 840 synthetic jobs, versioned projects/experience/learning/goals, explicit add/remove/replace updates, and targeted recall with source citations across conversations. Career items and preferences use one atomic Match Impact Preview. [Memory design, walkthrough and limits](docs/MEMORY_V3.md) · [Executed evaluation](evals/memory-v3-results.json).

**New: a memory-centered conversation and review workspace.** [Career Chat](https://devchiniwala.github.io/elip-intelligence-lab/chat/) makes lasting drafts, one-search filters and structured recall explicit. [Resume Review](https://devchiniwala.github.io/elip-intelligence-lab/resume/) adds per-change decisions and reviewed Markdown export using clearly labelled synthetic facts. Job details expose the normalized evidence used by matching. These are original implementations informed by the audit, not a copy of Elip's private architecture. [Design and contracts](docs/PRODUCT_V2.md).

**[Open the live demo →](https://devchiniwala.github.io/elip-intelligence-lab/)** No sign-in required. The GitHub Pages edition runs the same Python/FastAPI logic in a browser worker and persists SQLite in your device's IndexedDB. First load downloads Python and its dependencies; a banner reports progress. Your demo data is private to that browser. [How the Pages runtime works](docs/GITHUB_PAGES.md).

**Independent project:** not affiliated with Elip AI or Tsenta. All seeded people, companies, jobs and outcomes are synthetic. No private vendor infrastructure or proprietary source is used. This prototype never submits applications or contacts employers. Elip already publicly describes persistent preferences and explained matches; these are experimental extensions, not claims that Elip lacks those capabilities. [Public-source analysis →](docs/COMPETITIVE_ANALYSIS.md)

![Actual live GitHub Pages overview](docs/screenshots/live-pages.png)

## Product investigation

[Product teardown](PRODUCT_TEARDOWN.md) · [Observed architecture](OBSERVED_ARCHITECTURE.md) · [Competitive analysis](COMPETITIVE_ANALYSIS.md) · [Issue register](ISSUE_REGISTER.md) · [Proposed architecture](PROPOSED_ARCHITECTURE.md) · [Evaluation report](EVALUATION_REPORT.md) · [Roadmap](IMPLEMENTATION_ROADMAP.md).

The latest signed-in investigation used **Playwright in visible Chrome**: 54 assessed cases, **39 pass / 4 fail / 10 inconclusive / 1 unsupported**. Failures overlap across three issue clusters: dependent-city reset, available location evidence lost in chat filtering, and an unapproved rewrite broadening metric scope. PDF downloads also failed in the controlled session, with cause unknown. Current-versus-old intent, scoped comparisons, expiry recap and per-change resume review had useful positive results. [Sanitized evidence and limits](docs/evidence/elip-deep-memory-2026-11-29/README.md) · [Evaluation report](EVALUATION_REPORT.md) · [Three-page PDF review](output/pdf/Elip_AI_Product_and_Memory_Review.pdf). No case-count accuracy, proprietary architecture or hiring lift is claimed. The PDF and investigation receipts describe their frozen source release; the product iteration is documented separately.

## The problem

“Remote only” can become “remote or Bengaluru.” A conversational transcript or similarity search alone may surface the wrong version of that preference. Meanwhile, application outcomes can reveal what a candidate values, but an employer rejection is not evidence that the candidate dislikes the role.

The lab connects two inspectable loops: **preference → preview → explicit update**, and **application outcome → supported suggestion → preview → confirmation**.

## What works

| Capability | Behavior |
|---|---|
| Career Chat | Persistent conversations with explicit scope, durable proposals, revision-checked previews, source-linked recall and real ranked jobs that can be saved to the tracker. Unconfirmed drafts stay separate from active preferences. |
| Career Memory | Temporal preferences plus projects, experience, skills, education, achievements, goals, context and avoidances. Alias-aware vocabulary suggestions, targeted current/history/conversation recall, provenance, correction, retirement, deletion and restoration through preview. Learning never becomes an experienced qualification automatically. |
| Match Impact Preview | Real before/after rankings, new eligibility, exclusions, rank/score changes and reasons. Both calculations share a corpus, clock, retrieval orders and configuration. Previewing leaves active state unchanged; stale commits fail. |
| Matching | 840 reproducible jobs with 40 role titles; original 240 IDs preserved. Deterministic hard constraints, unknown-evidence separation, lexical/dense retrieval, RRF and documented personal reranking. Explanations cite actual profile, preference, career-item and job fields. |
| Interview continuity | Follow-up requests after one confirmed interview; separate meeting/request/event/outbox records, idempotent saves, status reconciliation, delivery retry and synthetic hiring-team responses. |
| Applications | Eight-stage Kanban and table, save/manual entry, notes, interview rounds, resume/deadline/follow-up metadata, archive, corrections and atomic event history. Optimistic changes roll back on server failure. |
| Resume Review | Synthetic facts only: target-role framing, grouping existing skills and scope-preserving benchmark phrasing. Apply or keep each change, resume after reload and export reviewed Markdown. Guards do not claim general prose factuality. |
| Outcome learning | Three distinct candidate frontend declines generate a traceable soft-preference suggestion. Review, edit, ignore, suppress or preview/confirm it. Employer rejection does not count. |
| Insights | Actual event-based conversions, status distribution, response intervals, reasons, confirmed changes and distinct recommended jobs saved. Denominators and missing data remain explicit. |
| Evaluation Lab | Executes fixtures, compares three systems, persists results and exposes sample sizes, observed timing and limitations. |
| Privacy | JSON export, actual tenant deletion and preference deletion with conservative redaction of copied personal artifacts. |

![Actual match impact preview](docs/screenshots/impact-preview.png)

![Actual Career Chat with an uncommitted preference draft](docs/screenshots/career-chat.png)

## Run it

### Docker with PostgreSQL and pgvector

```sh
git clone https://github.com/DevChiniwala/elip-intelligence-lab.git
cd elip-intelligence-lab
docker compose up --build
```

Open **http://localhost:3000**, then choose **Load canonical demo**. No credentials or model key are needed in synthetic demo mode. API: http://localhost:8000; interactive OpenAPI: http://localhost:8000/docs. Migrations and seed run before startup. The named PostgreSQL volume persists across restarts. Published ports bind to loopback.

### Without Docker: persistent SQLite

Requires Python 3.12+, Node 22+ and approximately 3 GB of free build space. Windows users can run `./scripts/setup.ps1`, then start the two processes below in separate terminals. On other systems:

```sh
python3.12 -m venv .venv
source .venv/bin/activate
pip install -e 'services/api[dev]' -c services/api/requirements.lock
cd services/api
alembic upgrade head
python -m app.seed
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

```sh
cd apps/web
npm ci
npm run dev
```

On Windows, activate with `.venv\Scripts\Activate.ps1`. The SQLite fallback uses local lexical scoring and signed feature-hash cosine retrieval, clearly labelled in the UI. It does not pretend to use PostgreSQL or a learned semantic model. Both profiles use the same domain services and persistence contracts.

Copy the API settings from [.env.example](.env.example) to `services/api/.env` if needed. The web server separately accepts `API_URL` (default `http://127.0.0.1:8000`) and optional server-only `API_TOKEN`; `apps/web/.env.local` is supported. Relative database paths resolve from the API's working directory.

## Walk through the canonical scenario

1. Choose **Load canonical demo** in Overview or Settings. This replaces the demo tenant's data with four career preferences, seven synthetic application records and three candidate frontend declines.
2. In Career Memory, enter `I am now open to remote or Bengaluru roles.` Inspect the real side-by-side preview. Cancel to leave memory untouched, or explicitly confirm.
3. Reload the page and inspect the location timeline. Restoring an older value opens another preview and appends a new version after confirmation.
4. Save a Job Match. In Application Tracker, move it Saved → Preparing → Applied → Interviewing. Open the drawer to record interview notes, resume version and dates. Inspect the original recommendation beside current compatibility.
5. In Insights, inspect supporting decline events. Preview and confirm the infrastructure suggestion. Existing hard constraints remain intact.
6. Run Evaluation Lab and inspect the executed results and limitations.

To start from an empty workspace, reset in Settings and send `I want paid Applied AI roles at early-stage startups and remote work only.` Preview/confirm the extracted preferences, then record three distinct candidate rejections for **Too much frontend** yourself. Supported scripted language and the structured editor are both usable without a key. Ambiguous, unsupported or unsafe negations ask for clarification.

### Explore the conversation and review workflows

Open **Career Chat**, choose **Remember this**, and propose `I am now open to remote or Bengaluru roles.` Reload to see the draft persisted while the current-memory rail stays unchanged. **Review match impact** opens the existing real preview; confirming updates the rail and records the source message. A draft based on an old revision asks for a new update. **This search only** runs real ranking with explicit location/negative-term filters. **Recall memory** accepts a question and lets you choose current memory, history, conversations or all sources. Returned quotations carry source references and state labels. Demo mode uses finite vocabulary/rule extraction, not a general chatbot. Composer search filters remain visible until cleared and never become saved memory.

Open **Resume Review**, select a synthetic opportunity and create a review. Inspect missing requirements, compare each source/proposal, choose **Keep mine** or **Apply change**, and reload to verify progress. Download reviewed Markdown after all decisions. The additional 35 ms benchmark is an original synthetic fixture, not a claim about the user or their resume. No file parsing or unrestricted model tailoring is implied.

![Actual per-change synthetic resume review](docs/screenshots/resume-review.png)

<details>
<summary>More screenshots from the running application</summary>

![Career memory with source-cited recall](docs/screenshots/memory-v3.png)
![Job matches](docs/screenshots/matches.png)
![Application pipeline](docs/screenshots/tracker.png)
![Event-derived insights](docs/screenshots/insights.png)
![Executed evaluation](docs/screenshots/evaluation.png)

</details>

## Architecture

```mermaid
flowchart LR
  UI[Next.js · TanStack Query · feature views] --> Proxy[Server-side API proxy]
  Proxy --> API[FastAPI modular monolith]
  API --> Memory[Temporal memory + revision guards]
  API --> Matching[Constraints · retrieval · RRF · reranking]
  API --> Tracker[Applications + atomic events]
  Tracker --> Feedback[Traceable suggestions]
  Feedback --> Memory
  API --> Evaluation[Executed fixtures + diagnostics]
  Memory --> DB[(PostgreSQL + pgvector\nor persistent SQLite)]
  Matching --> DB
  Tracker --> DB
  API -. optional .-> LLM[Strict-schema OpenAI extraction]
```

```mermaid
sequenceDiagram
  Candidate->>API: Propose preference change
  API->>Memory: Read current versions and revision
  API->>Matching: Rank current + proposed on one snapshot
  Matching-->>Candidate: Eligibility, rank/score deltas and evidence
  Candidate->>API: Confirm preview
  API->>Memory: Validate revision, corpus, profile, embeddings, config and expiry
  Memory->>DB: Atomically append versions/sources and advance revision
  API-->>Candidate: Updated memory and recalculated matches
```

```mermaid
flowchart LR
  Application[Application outcome] --> Events[(Atomic history)]
  Events --> Rules[Repeated distinct candidate declines]
  Rules --> Suggestion[Inspect · edit · ignore · suppress]
  Suggestion --> Preview[Shared impact preview engine]
  Preview --> Confirm[Explicit confirmation]
  Confirm --> Soft[New user-confirmed soft preference]
  Soft --> Ranking[Recalculate recommendations]
```

The backend separates extraction, memory, matching, applications/feedback and evaluation services, with shared SQLAlchemy transaction scope. Frontend features live in separate modules under `apps/web/src/features`; shared presentation and API contracts are explicit. [Design rationale](DESIGN.md), [architecture decisions](docs/ADR.md), [API contract](docs/API_CONTRACT.md), [OpenAPI schema](docs/openapi.json).

## Measured evidence

The follow-up release passed **169 backend tests on each database** (**93.67% SQLite / 94.12% PostgreSQL statement coverage**), **15 server browser tests**, **8 frontend unit tests**, and **4 Pages workflows**. Both database profiles also passed all **8 follow-up evaluation probes** and **16 offline audit tests**. [Quality CI](https://github.com/DevChiniwala/elip-intelligence-lab/actions/runs/46283682237) and [Pages deployment](https://github.com/DevChiniwala/elip-intelligence-lab/actions/runs/46283682480) passed on `2b9ade2`. Three public workflows passed initially, including follow-up acceptance and reload persistence. The memory workflow hit static JavaScript connection resets before initialization, then passed on a targeted rerun of the unchanged deployment. [Execution receipt](docs/introductions-verification.json). These are synthetic prototype checks, not Elip quality measurements.

Memory v3 passed **140 backend tests on each database** (**93.26% SQLite / 93.79% PostgreSQL coverage**), **11 server browser tests**, **2 frontend unit tests**, and **3 Pages workflows**. [Quality CI](https://github.com/DevChiniwala/elip-intelligence-lab/actions/runs/46261404148) and [Pages deployment](https://github.com/DevChiniwala/elip-intelligence-lab/actions/runs/46261404077) passed on `7700a0a`. All three workflows also passed against the public URL, checking actual Python/SQLite persistence and no HTTP API-server calls or failed application static requests. [Execution receipt](docs/memory-v3-verification.json).

Memory v3 adds a separate executed fixture: **22/22 exact preference extraction cases** (canonical values, operation and strength), **5/5 targeted recall queries**, and **5/5 supported source quotations**. A local scale run indexed all **6,000 sources** (1,000 career items + 5,000 messages), recalled a specific item and older message, and returned no invented result for an unknown query. Five sequential queries measured **1,407.31 ms median / 1,426.91 ms observed maximum**; initial indexing took **28,551.72 ms**. These small authored fixtures do not establish general language reliability. Full data, expanded-ranking results and limitations: [memory-v3-results.json](evals/memory-v3-results.json). The original ranking fixture below stays fixed at 240 jobs.

The earlier conversation/review release passed **101 backend tests on both databases** (**95.29% SQLite / 95.43% PostgreSQL coverage**), **nine server browser tests**, **two frontend unit tests** and **two Pages browser workflows**. [Quality CI](https://github.com/DevChiniwala/elip-intelligence-lab/actions/runs/46219245841) and [Pages deployment](https://github.com/DevChiniwala/elip-intelligence-lab/actions/runs/46219245799) passed on `386f596`. The two full workflows then passed against the public URL in 1.1m. [Exact execution receipt](docs/product-v2-verification.json).

The prior audit-release receipts below belong to their named source commits, including the PDF review's frozen source. Current conversation/review work and its verification are described in [PRODUCT_V2.md](docs/PRODUCT_V2.md); prototype tests and Elip observations remain separate.

The earlier audit release recorded **85 passing tests on SQLite and PostgreSQL**, with **94.61% SQLite coverage** and **94.37% PostgreSQL coverage**. [Quality CI](https://github.com/DevChiniwala/elip-intelligence-lab/actions/runs/46213291931) passed both database profiles, web checks and Docker Compose. Frontend validation includes lint, strict types, a production build, **2 unit tests** and **6 browser tests**, including WCAG A/AA checks on seven routes, mobile navigation, rollback and temporary search isolation. [Pages deployment](https://github.com/DevChiniwala/elip-intelligence-lab/actions/runs/46213291849) built and browser-tested the static export, then deployed successfully. The public app document returned HTTP 200 afterward; an earlier full public-URL workflow is retained in the dated verification history. See [VERIFICATION.md](docs/VERIFICATION.md) and [the research release receipt](docs/research-verification.json). Twelve offline audit tests validate the observation fixtures and metric-scope regression; eight new deep-audit crops were reviewed. [Current execution receipt](docs/deep-audit-verification.json). These are independent prototype/fixture checks, not Elip product quality scores.

The historical v1 SQLite-profile evaluation over 240 jobs, **one query** and **13 engineer-authored graded judgments** produced:

| System | Precision@5 | Recall@10 | NDCG@10 | Top-ten constraint violations |
|---|---:|---:|---:|---:|
| Lexical baseline | 0.000 | 0.143 | 0.115 | 90% |
| Hybrid + hard filters | 0.600 | 0.429 | 0.763 | 0% |
| Temporal memory + personal reranking | 0.600 | 0.857 | 0.867 | 0% |

Scripted category extraction precision/recall were 1.0 over 12 cases. These small synthetic results do **not** establish general language reliability, real-world ranking improvement or hiring lift. The full measured artifact is [evals/latest.json](evals/latest.json); [EVALUATION.md](EVALUATION.md) defines methodology and limitations.

## Follow-up walkthrough

Load the canonical demo in Settings, open the Interviewing Applied AI application in the tracker, **Mark completed**, then **Request follow-up**. Optional Demo delivery controls exercise a saved request with a failed notification; **Retry delivery** preserves that request. The inline/global demo hiring-team inbox can accept the proposed time and create the next meeting. Reload preserves both rounds. [Actual running UI](docs/screenshots/follow-up.png) · [Executed synthetic probes](evals/follow-up-results.json).

## Validate and reproduce

```sh
cd services/api
ruff check app tests migrations
pytest --cov=app --cov-report=term-missing --cov-report=xml --cov-fail-under=80
python ../../scripts/evaluate.py
python ../../scripts/evaluate-follow-ups.py
python ../../scripts/evaluate-memory.py --scale
python ../../scripts/export-dataset.py
cd ../../apps/web
npm run lint
npm run typecheck
npm test
npm run build
npx playwright install chromium
npm run test:e2e
```

Activate the Python environment before Playwright so its server command uses installed API dependencies. Browser tests use the local synthetic database and reset demo records. `PLAYWRIGHT_CHROMIUM_EXECUTABLE` can point to an existing Chrome executable; CI installs Chromium. Tests exercise real database transactions; provider failures are mocked without making paid requests.

## Stack, deployment and limits

Next.js App Router, strict TypeScript, Tailwind, shadcn-style Radix components, TanStack Query, dnd-kit, Motion and Lucide. Python 3.12+, FastAPI, Pydantic, SQLAlchemy, Alembic, PostgreSQL/pgvector and full-text search. Pytest, Ruff, Vitest, Playwright/axe, Docker Compose and GitHub Actions. No Redis, queues or orchestration framework.

[Deployment documentation](docs/DEPLOYMENT.md) covers the published GitHub Pages edition and server preparation for Vercel and Railway. **Demo mode is for synthetic data only.** The optional token-backed server web proxy is a single-tenant gateway requiring deployment access control; it is not public multi-user authentication. See [SECURITY.md](SECURITY.md).

The offline embedding is reproducible feature hashing, not a learned model. The parser has a finite grammar; compensation comparisons use annual INR. Reminders are stored dates, without external notifications. Feedback currently models repeated frontend declines. Implicit ranking and cross-encoder reranking are deferred. Live extraction has structured validation and failure tests but has not been benchmarked using a paid provider. At this corpus size, retrieval orders are computed over the full fixed snapshot and hard filtering gates returned candidates before personalized scoring. Larger corpora need versioned snapshot storage, retention limits and measured retrieval cutoffs.

An existing career platform can integrate either feature vertical through its own candidate/corpus and authentication adapters. This code does not assume Elip's private architecture.

MIT licensed. Contributions should preserve provenance, transaction boundaries, explicit consent and the synthetic-data distinction.
