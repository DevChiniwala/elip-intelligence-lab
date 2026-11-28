# Shared contracts

The authoritative wire schema is generated FastAPI OpenAPI at `/openapi.json`. Frontend types live in `apps/web/src/lib/types.ts`; review changes alongside docs/API_CONTRACT.md. A generated client package is deferred until contracts stabilize. No runtime application state is shared between frontend and backend.
