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

The backend retains one upstream Starlette/httpx deprecation warning. No passing claim is made for a paid LLM benchmark or manual screen-reader testing. No public application deployment is claimed.

The first CI pass validated SQLite and PostgreSQL but exposed commit-before-response timing and Docker startup retry issues. Both were fixed, including an ASGI response-boundary regression test. [The next CI run](https://github.com/DevChiniwala/elip-intelligence-lab/actions/runs/46158180884) passed all four jobs: SQLite (70 tests), PostgreSQL (70 tests), web (build, lint, strict types, 2 unit and 5 browser tests), and a real Docker Compose HTTP workflow using PostgreSQL full-text/pgvector retrieval. The machine-readable receipt is docs/ci-verification.json. Ranking evaluation also freezes its fixture clock to prevent freshness drift on later dates.

The test corpus and candidate data are fabricated. Evaluation relevance labels are engineer-authored for a single query. These checks establish behavior of this prototype, not real-world hiring performance.
