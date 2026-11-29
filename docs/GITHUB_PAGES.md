# GitHub Pages runtime

GitHub Pages is a static host. The published demo therefore runs the **same Python domain services and FastAPI routes inside a dedicated browser worker**, rather than claiming that Pages hosts PostgreSQL or an HTTP API server.

The exported Next.js UI sends JSON requests to the worker. Pyodide 314.0.8 loads compatible FastAPI, Pydantic and SQLAlchemy packages. The archive contains the repository's `app/`, Alembic migrations and a small ASGI adapter. Memory, retrieval/ranking, previews, application events, feedback and evaluation all execute the existing Python implementation. There are no hardcoded match responses or a second TypeScript ranking engine.

```mermaid
flowchart LR
  Pages[GitHub Pages static assets] --> UI[Next.js exported interface]
  UI --> Worker[Serialized Python worker]
  Worker --> ASGI[Same FastAPI routes and domain services]
  ASGI --> SQLite[(SQLite file)]
  SQLite --> IndexedDB[(Device-local IndexedDB persistence)]
```

SQLite commits are checkpointed and synced to IndexedDB before the worker acknowledges a request. A Web Lock prevents two tabs from overwriting separate copies of the same database. Reloading the page restores the SQLite file. New visitors receive an independent synthetic canonical scenario. Reset, export and deletion act on that visitor's local data. Clearing site storage removes the demo database; it is not shared across browsers or devices.

The browser profile uses deterministic extraction and local feature-hash embeddings. It does not accept a paid provider key or provide server PostgreSQL/pgvector execution. The original Docker/API deployment remains available for those server capabilities. The worker adapter executes sync callables inline because the worker has one Python execution thread; native-server thread behavior is unchanged.

First load downloads the pinned Python runtime/packages from public distribution endpoints and can take several seconds. A visible banner reports actual initialization stages. A current browser with IndexedDB and Web Locks is required. This is a browser-persisted demo, not a multi-user backend service or an offline-first installation.

## Build and verify

```sh
python scripts/package-browser.py
node scripts/build-pages.mjs
cd apps/web
npx playwright test --config playwright.pages.config.ts
```

The build stages a sanitized copy under `.local/pages-build`, removes server-only route handlers from that copy, and generates literal static routes under `/elip-intelligence-lab/`. The original Next.js server source is preserved. Only public Python source/migrations are archived; no environment files, credentials or local databases are included.

The exported routes now include Career Chat and Resume Review. The post-build
`pages-segment-aliases.mjs` retains segment payloads and adds byte-identical aliases
for the dot-separated URLs requested by the observed static client. This avoids
missing-payload fallback on static hosts without requiring server rewrites. Pages
tests assert no failed app-path static responses; they use a separate artifact
directory from the server browser tests.

The second Pages workflow exercises conversation draft persistence, preview/commit,
the current-memory rail, three resume decisions, persistence after reload and actual
Markdown download. Alembic upgrades an existing local database instead of replacing
it; migration regression tests preserve an existing preference and its revision.

The Pages workflow runs lint/types/unit tests, builds the static export, then verifies real Python execution, isolated state, preview/commit, SQLite persistence across reload, job saving, application transitions, feedback confirmation, evaluation and export. It also checks that the frontend makes no HTTP requests to `/api/v1/`. Publishing is gated on that check. The normal Quality workflow continues validating the server profiles.

Primary references accessed 2026-11-28: [GitHub Pages hosting](https://docs.github.com/en/pages/getting-started-with-github-pages/what-is-github-pages), [custom Pages workflows](https://docs.github.com/en/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages), [Pyodide package loading](https://pyodide.org/en/stable/usage/loading-packages.html), [persistent file systems](https://pyodide.org/en/stable/usage/file-system.html), [Next.js static exports](https://nextjs.org/docs/app/guides/static-exports).
