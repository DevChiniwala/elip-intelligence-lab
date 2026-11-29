# Proposed architecture: independent implementation

This is the original `elip-intelligence-lab` design, **not a description of Elip's internals**. The public sources support preference continuity and explained fit. Authorized UI observations now motivate a consistent candidate-card/verified-shortlist contract; they do not reveal private ranking internals. [DESIGN.md](DESIGN.md) covers the original rationale.

```mermaid
flowchart LR
  UI[Next.js interface] --> API[FastAPI validation + tenant scope]
  API --> Extract[Finite demo extractor / structured live adapter]
  Extract --> Draft[Proposed changes / clarification]
  Draft --> Preview[Isolated before / after snapshot]
  Preview --> Confirm[Explicit revision-checked commit]
  Confirm --> Memory[(Bitemporal preference versions + provenance)]
  UI --> Context[This-search-only location / negative terms]
  Context --> Match[Shared retrieval and ranking]
  Memory --> Hard[Authoritative hard constraints]
  Hard --> Match
  Corpus[(Synthetic corpus + embeddings)] --> Match
  Match --> Explain[Field-grounded reasons + missing evidence]
  Explain --> App[Saved application + original context]
  App --> Events[(Atomic status / outcome events)]
  Events --> Suggest[Actor-aware heuristic suggestion]
  Suggest --> Preview
  API --> Eval[Executed regression fixtures / honest metrics]
```

## Endorsed recommendations versus retrieved candidates

The observed UI-COUNT-01 case returned nine visible cards for a five-result request before introducing a four-job shortlist. A later more explicit request returned one card and one final named role, respecting the cap. A possible early-rendering pipeline is only a hypothesis. Independently, define a shared response with `eligible`, `needs_verification`, `excluded`, `requested_limit`, evidence references and a run ID. Apply the limit to the endorsed `eligible` collection after validation; generate cards and summary from the same IDs. Exploratory candidates, if displayed before verification, need a distinct label and final reconciliation.

The lab already separates unknown evidence from eligible matches and applies structured constraints. This is an integration contract proposal, not a claimed Elip fix. An offline nine-card observation fixture detects the historical mismatch without contacting Elip. A host integration should test ID equality, limit adherence and delayed-verification behavior in its own UI/API path. Additional validation may increase time to first endorsed result; measure both consistency and latency.

## New evidence-backed integration guards

- Preserve dormant dependent location values when changing work mode; make active versus retained state explicit. CITY-01 demonstrates why a scope update must not silently erase unrelated selections.
- Normalize job metadata and description fields into one provenance-backed evidence model. LOC-02 shows that safe unknown handling still loses useful recall if known metadata is omitted. Measure false unknowns as well as unsafe inclusions.
- Preserve metric scope and conditions with values/units in resume claims. The executed synthetic fixture reuses the existing structured checker and catches an unchanged number with a changed metric/qualifier. It does not solve automatic prose understanding.
- Treat export readiness and delivery failure as explicit states; investigate EXPORT-04 without weakening browser or authentication controls.

These are original integration proposals, not patches to proprietary Elip code. The application runtime is unchanged by this research update. [Deep-audit results](EVALUATION_REPORT.md).

## State and authority

Preference values have separate valid and transaction times. Clear updates append versions; restores append another version. Current constraints come from structured records, not nearest-neighbor transcript retrieval. An expected revision plus transactional compare-and-swap prevents lost updates. Privacy deletion erases source/version data and conservatively redacts copied recommendation and application snapshots.

Search context is a distinct request object. It is retained with the **match-run audit**, but never becomes an active preference or future-search input. Request-specific work locations are intersected with existing hard constraints. A temporary on-site request cannot silently relax remote-only memory; the user must make a lasting change through preview/commit. A subsequent request without context uses memory alone.

Explicit negative keywords support hard exclusion or a reversible soft penalty. The current English lexical implementation matches complete normalized tokens; it is not semantic understanding or a trained preference model. Soft deductions are five compatibility points per matching term, capped at fifteen; configuration is recorded. Explanations expose the matched terms, job reference and deduction. Hard negatives take precedence over verification-bucket placement. This prototype does not infer protected attributes or employability from outcomes.

## Fair previews and grounded explanations

Both sides of a memory preview share corpus/profile hashes, embedding identity, retrieval order, ranking configuration and clock. No active state changes until an explicit commit. Changed memory/corpus/config/embedding state or expired validity makes a preview stale. Explanations derive shared skills and constraint decisions from structured source fields; unknown salary/location/authorization remains unknown. Compatibility is never labelled hiring probability.

An application captures the original memory revision, explanation and temporary context. Current compatibility can change while that historical record remains inspectable. Application status and corresponding event append commit atomically; idempotency protects retried transitions. Candidate, employer, temporary and unknown feedback have separate meanings. Three distinct qualifying candidate declines can suggest a soft preference; only confirmation makes it durable.

## Deployment and integration boundaries

The modular monolith uses PostgreSQL full-text search and pgvector in its server profile. A persistent SQLite/local lexical and feature-hash alternative enables key-free review. GitHub Pages runs the same Python/FastAPI services in a serialized Pyodide worker, persisting SQLite through IndexedDB; it is not a hosted multi-user PostgreSQL API.

An existing career platform could supply identity, a licensed/versioned corpus, its candidate profile and a structured extraction provider. Integrate either memory/preview or application/feedback independently. Do not assume the host's database, orchestration, embeddings or model provider. Start with the API contracts and transaction boundaries; add queues or learned ranking only when measured needs justify them.

## Trade-offs and deferred work

Local feature hashing, lexical negatives and initial ranking weights are transparent heuristics. Request context currently exposes location and keyword exclusions; it is not a complete semantic intent language. Resume claim fixtures compare supplied synthetic structured facts, not unrestricted generated prose. The synthetic labels were authored by the coding agent, without independent human adjudication. Real-world relevance requires multiple consented profiles, repeated cohorts and independent judgments. Large corpora require snapshot retention and retrieval cutoffs. None of these limitations imply that Elip uses the same implementation or has the same limitations.


## Interview continuity and follow-up introductions

Separate introduction requests, interview meetings, append-only events and notification deliveries. Preserve earlier rounds; enforce one pending request per application without prohibiting later requests. Outcome confirmation follows elapsed meeting times. Each command has a scoped idempotency key and payload fingerprint; conditional versions protect concurrent changes.

Persist the request/event/outbox together, then process delivery in a later transaction. The lab's adapter delivers only to its own clearly labelled demo hiring-team inbox. Accepting creates a separate meeting atomically; failed or uncertain responses trigger reconciliation, not a new request. Meeting/employer outcomes never automatically become career preferences. [Detailed state and API contracts](docs/INTRODUCTIONS.md).
