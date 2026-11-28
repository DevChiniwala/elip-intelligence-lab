# Architecture decisions

## 001 — Modular monolith and two storage profiles

FastAPI services share one SQLAlchemy transaction and relational database. PostgreSQL 16 with pgvector is the deployment profile. SQLite is an explicit persistent, no-Docker developer fallback with equivalent domain behavior and in-process lexical/cosine retrieval. PostgreSQL uses native tsvector/GIN and vector distance queries. Neither fallback is represented as a trained semantic model.

## 002 — Temporal memory is authoritative

A stable preference identity owns append-only versions and source records. Valid-time intervals describe applicability; recorded/superseded times describe knowledge. A per-user revision compare-and-swap serializes changes, including new categories. Every mutation and its sources commit together. Deletion removes values and redacts copied personal snapshots and conversation text. Restoring creates a new version. Hard constraints come only from explicit statements or user confirmation.

FastAPI database dependencies use function scope: commit finishes before a success response starts. A regression test observes persistence from a second session at the ASGI response boundary. Request-scoped cleanup could otherwise let an immediate client refetch see stale data.

## 003 — Isolated reproducible previews

Store the complete job corpus snapshot, profile, memory revision, model ID, ranking weights and before/after results with each preview. Compute both rankings using those inputs and one clock. Commit checks memory revision, profile/corpus fingerprints, configuration and preview expiry; no active memory changes before commit. A feedback suggestion uses the same service.

## 004 — Event-oriented applications

The application row is a projection. Every transition has a unique idempotency key and version, committed atomically with the row. Corrections are labelled events and preserve history. Recommendation snapshots retain original explanation and preference versions.

## 005 — Reliable offline AI, optional live extraction

Deterministic rules deliberately support a finite, documented grammar. Unrecognized or ambiguous language produces clarification. Optional OpenAI structured JSON extraction is bounded by timeouts and Pydantic validation, and cannot bypass inferred/explicit guards. Job descriptions never enter an instruction channel. Embeddings use reproducible signed feature hashing; quality limits are measured, not hidden. Cross-encoder support is deferred rather than adding an unverified model dependency.

## 006 — Authentication boundary

Local demo uses a fixed synthetic identity with demo mode clearly visible. Non-demo uses per-tenant bearer tokens configured in environment; all reads/mutations scope ownership in the service. This is a deployable PoC boundary, not a substitute for production OIDC/session management.
