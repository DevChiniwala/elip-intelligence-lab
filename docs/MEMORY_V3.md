# Memory v3 implementation decisions

Original, English-first career memory for technology and adjacent roles. Preserve
the existing preference and preview APIs, synthetic IDs, PostgreSQL server profile
and device-local SQLite/Pyodide edition. No model key is needed by default.

1. A versioned original catalog supplies canonical concepts, aliases and role/skill
   metadata. Related concepts aid discovery; only reviewed equivalences satisfy
   hard requirements. Unknown terms can be retained as quoted personal context.
2. Preference operations are additive/removal/replacement, defaulting to replacement
   for old clients. A removed last value appends a retraction, not privacy deletion.
3. Career items are independently versioned with valid/transaction times. Explicit
   experience is distinct from interest/learning/aspiration. Avoidances are typed
   items with explicit strength. Nothing becomes authoritative before confirmation.
4. The existing preview engine compares preference and item changes together under
   one corpus/config/catalog/clock snapshot, then commits one revision atomically.
   Old ready previews without the new snapshot identity become stale safely.
5. A rebuildable owner-scoped document index references preferences, career items
   and conversation messages. Current/historical/conversation scopes are separate;
   hard constraints are read from relational state, never retrieved as authority.
   Search uses lexical + feature-hash RRF locally and FTS/pgvector on PostgreSQL.
6. Existing job IDs and the original 240-job benchmark stay fixed. Six hundred new
   synthetic jobs demonstrate broader terms; expanded relevance labels are reported
   separately. Index backfill is idempotent, and migrations preserve existing data.
7. Privacy deletion erases versions/index entries and redacts copied artifacts;
   export includes all new records. Recall is bounded and source-cited, while
   retained history remains paginated and searchable across conversations.

Verification includes value/operation/strength extraction fixtures, term ambiguity,
preview isolation/staleness, temporal history, expiry, duplicate handling, tenant
isolation, real deletion, both databases, browser workflows and Pages. Scale probes
use 1,000 career items and 5,000 messages and report actual latency/index coverage.

## Walkthrough

Enter `I built Orchid telemetry using Kubernetes and OpenTelemetry; I am learning Rust` in Career Memory. Inspect both items in Match Impact Preview: cancel leaves active state untouched; confirm creates one shared revision. Search for `k8s` to retrieve the Kubernetes quotation. Start a new Career Chat, choose Recall memory, and ask `What did I build with Kubernetes?`. The original record and source message remain identifiable across sessions.

Edit a project and inspect its timeline. Restoration appends a version through preview. The history search scope finds retired records and provides an item-history action. Privacy deletion removes the item and every version, redacts copied artifacts and clears the derived index. A structured career-item editor preserves unfamiliar terms exactly without pretending the finite grammar understood them.

After saving `Remote only`, propose `I am open to Bangalore`: the reviewed operation adds Bengaluru and retains remote and the existing strength. The preference editor also offers explicit add/remove/replace. Try `MLOps roles only`, `I enjoy k8s and Terraform`, `I prefer C++ and C#`, or `Never show frontend roles`. Tentative wording asks for clarification; safe clauses can still be proposed with unresolved issues displayed separately.

## Boundaries

```mermaid
flowchart LR
  Text[Untrusted career statement] --> Extract[Catalog + clause rules / optional provider]
  Catalog[467 original concepts] --> Extract
  Extract --> Draft[Preference operations + quoted career items]
  Draft --> Preview[Same corpus / profile / catalog / clock]
  Preview --> Confirm[Explicit confirmation + one revision guard]
  Confirm --> Pref[Temporal preferences and sources]
  Confirm --> Items[Career items and append-only versions]
  Pref --> Index[Disposable owner-scoped source index]
  Items --> Index
  Chat[Persisted conversations] --> Index
  Index --> Recall[Lexical + hash-vector RRF with citations]
  Pref --> Constraints[Relational hard constraints]
  Items --> Constraints
  Constraints --> Rank[Eligibility then ranking]
  Recall --> Context[Bounded quotations; no constraint authority]
```

`career_items` supplies stable identity/kind. `career_item_versions` contains original text, terms, claim type, source provenance, valid/transaction intervals, version and retraction status. An edit closes the transaction interval and appends a version. Exact repeated kind/text retains one identity with multiple provenance references. Different wording stays separate until the user corrects it; there is no speculative semantic merge.

`memory_documents` is a rebuildable projection with source identity, owner, normalized terms, temporal bounds and model/catalog identity. Current hard constraints come from relational state. SQLite uses exact lexical/concept overlap and signed hash-vector cosine/RRF; PostgreSQL orders through FTS and pgvector. An overlap gate prevents hash collisions from becoming fabricated recall. These vectors are not a learned semantic model. Reconciliation is synchronous and idempotent, so a successful response never implies partially indexed state. Current queries apply temporal predicates in SQL; conversation/message retrieval uses bounded cursor pages.

A compare-and-swap revision covers both preference and item writes. Failure rolls back all writes and the revision. Preview uses one corpus, profile, retrieval order, catalog and clock. Commit validates those snapshots and configuration, embedding identity, lifecycle and expiration. Saved explanations are recalculated against the same snapshot with real persisted IDs. Applications retain original item/preference context separately from current compatibility.

Only explicit, self-reported experienced skill items augment qualifications. Projects, learning and goals contribute bounded intent context, never claimed proficiency. Soft avoidances deduct five compatibility points per matching item, capped at fifteen; hard avoidances filter deterministically. Alias equivalence can normalize k8s/Kubernetes; related technologies such as Docker/Kubernetes are not interchangeable qualifications.

## Contracts

All paths are under `/api/v1`, scoped to the authenticated owner.

| API | Purpose |
|---|---|
| `GET /memory/vocabulary?q=&kind=&limit=` | Alias lookup, catalog identity and totals; maximum 500 results |
| `GET /memory/items?valid_at=&known_at=` | Current or reconstructed career items |
| `GET /memory/items/{id}/history` | Item versions and provenance |
| `DELETE /memory/items/{id}?expected_revision=` | Actual version deletion and copied-artifact redaction |
| `GET /memory/search?q=&scope=&limit=` | Current/history/conversations/all; maximum 50 cited results |
| `POST /memory/reindex` | Idempotent owned index rebuild |
| `POST /matches/preview` | `changes` plus `item_operations`, one expected revision |
| `GET /conversations?before=&limit=` | Newest-created thread pages; maximum 100 |
| `GET /conversations/{id}?before=&limit=` | Newest message pages, returned chronologically; maximum 200 |

Preference operations default to replace for compatibility. Add/remove preserve the existing strength and temporary expiry. An item operation is create/update/retract; update/retract require an owned ID. Only avoidance items can be hard. Inferred items cannot claim experience or hard constraints. Recall turns accept the actual question and `recall_scope`; old clients still receive `remembered_preferences`, while new clients render `memory_results`. Export includes every career item history, independent of recall limits. See generated OpenAPI.

## Executed measurements and limits

The [local artifact](../evals/memory-v3-results.json) records 22/22 exact preference cases, five targeted recall queries over four items and five supported quotations. Extraction compares canonical value sets, operations and strength; item semantics have separate pytest tests. These are engineer-authored regression fixtures, not independent general-language labels. Four expanded family-level relevance queries over 840 jobs are reported separately, including weak results, with no improvement claim.

The scale probe indexed 6,000/6,000 sources. First indexing took 28.55 seconds on the local Windows/Python machine; five sequential queries, including reconciliation, measured a 1.41-second median and 1.43-second maximum. It retrieved a specific item and older conversation marker, and returned no matches for an unknown term. An initial probe exposed trailing-period and repeated-tokenization defects; the committed artifact is the rerun after fixing them. Five samples cannot establish production latency. CI executes separate SQLite/PostgreSQL probes and uploads their artifacts.

Storage is external to the LLM: retained records are bounded by database/browser capacity, while provider context is limited to active preferences, ten relevant quotations and eight recent messages with text limits. Demo extraction does not resolve arbitrary pronouns, import resumes or infer proficiency from projects. Salary interpretation stays annual INR. Synchronous index reconciliation and exact ranking are small-corpus choices; production volume needs incremental indexing, retention controls, immutable corpus snapshots and load tests. Pages is device-local, not cross-device sync or a private-data vault.


## Publication verification

Published source `7700a0a4b23c16aaa6df92cb0c3c4814ecf674bf`. Both database profiles passed 140 tests; statement coverage was 93.26% SQLite and 93.79% PostgreSQL. Eleven server-browser tests, two frontend unit tests, all three Pages workflows, Docker Compose smoke and lint/type/build checks passed in [Quality CI](https://github.com/DevChiniwala/elip-intelligence-lab/actions/runs/46261404148) and [Pages CI](https://github.com/DevChiniwala/elip-intelligence-lab/actions/runs/46261404077). All three workflows then passed against the actual public app. [Machine-readable receipt](memory-v3-verification.json).

Existing server installations should run `alembic upgrade head` and restart the API; seeding adds missing synthetic jobs. Pages applies migrations to its existing device-local database on initialization. The first recall reconciles the source index, and the explicit rebuild action is idempotent. Old ready previews fail closed and need a fresh comparison after the catalog/configuration change. Ordinary migrations and seed upgrades preserve original job IDs and application records.
