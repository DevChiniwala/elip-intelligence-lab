# Deployment preparation

No public app deployment is claimed. Repository publication and passing CI are separate from hosting a running application.

## Local PostgreSQL

Run `docker compose up --build`. PostgreSQL includes pgvector; the API migrates and seeds before starting. Both published ports bind to loopback. The named database volume survives restarts. Use a real secret instead of the local-only password on a shared host. For multi-instance deployments, run migrations once in a release step rather than racing startup migrations.

## Railway / equivalent API host

Use the `services/api` Dockerfile. Provision PostgreSQL with the vector extension available and set `DATABASE_URL=postgresql+psycopg://...` through the host secret store. Confirm TLS requirements with the host. The container respects `$PORT` and runs as a non-root user; the health route is `/health`.

For an isolated reviewer demo, keep synthetic-only mode and protect the host with access control. For non-demo API use, set `DEMO_MODE=false`, provision tenants using `python ../../scripts/provision.py <id>` from `services/api`, and configure long random tokens via `TENANT_TOKENS`. Real data requires production authentication and the controls in SECURITY.md.

`LLM_PROVIDER=demo` needs no paid dependencies. Optional `LLM_PROVIDER=openai` requires `OPENAI_API_KEY`; the model is configurable via `OPENAI_MODEL`. Keys stay server-side. Configure CORS for the actual web origin, ingress rate limits, HTTPS, backups and retention before real candidate use.

## Vercel web

Set project root to `apps/web`, Node 22+, build `npm run build`, and server environment `API_URL` to the API base URL. If needed, set `API_TOKEN` as a server secret; never expose it with a `NEXT_PUBLIC_` prefix. The proxy returns an actionable 503 when upstream is unavailable.

A configured proxy token makes this a single-tenant gateway. Protect it with deployment access control or implement authenticated per-request sessions. Configuring a token alone does not authenticate visitors. API operations still enforce tenant ownership.

## Review commands

Run migration, seed, backend tests/coverage, frontend lint/typecheck/unit tests/build and Playwright before accepting a deployment. GitHub Actions covers SQLite and PostgreSQL and stores coverage/failure artifacts. docs/VERIFICATION.md and EVALUATION.md record executed evidence and limits. Screenshots must come from the running app.
