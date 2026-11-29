# Security and privacy

An independent synthetic proof of concept. No employer submission, recruiter messaging or email access is implemented.

Server demo mode maps visitors to a shared fabricated tenant. Do not use it for personal data or expose it as an authenticated multi-user service. Non-demo API mode requires per-tenant bearer tokens configured in `TENANT_TOKENS`; tenants must be provisioned separately. Every user-specific query or mutation scopes ownership to authenticated identity. Bodies cannot select a tenant.

The GitHub Pages edition instead creates a separate SQLite database in each visitor's browser, persisted through IndexedDB. Its API calls execute locally in a serialized Python worker. The public bundle contains source code and migrations, never server credentials or databases. Python dependencies are downloaded from pinned public distribution endpoints. A Web Lock prevents concurrent tabs from overwriting storage. Clearing site data removes this demo database; local browser storage is not an encrypted vault or a cross-device backup. Use synthetic inputs for the demo.

The Next.js proxy keeps `API_TOKEN` server-side. A configured token makes that web deployment a single-tenant gateway, so protect it with hosting access control. It does not authenticate visitors. Real candidate use requires OIDC/signed sessions with per-request identity, TLS, least-privilege database access, encrypted backups and retention controls.

SQLAlchemy binds input values. Pydantic bounds and validates requests. React renders descriptions as text, without raw HTML. Request logs contain route templates, request IDs, method, status and duration, never bodies, tokens or personal statements. Diagnostics retain at most 200 process-local records. The process-local rate limiter is a development safeguard; distributed ingress limiting is required for multiple workers.

External job descriptions are data, never instructions. Explanations use field-grounded deterministic templates. Optional live extraction uses strict structured output, source-substring validation, explicit/inferred guards and timeouts. Failures cannot commit memory. A mocked failure test is not a live-provider quality benchmark.

Preference deletion removes all its versions and source rows. Shared source statements can contain multiple preferences, so deletion conservatively redacts tenant conversation text, retained source quotations, match/preview/application recommendation snapshots and suggestion proposals, and removes evaluation artifacts. Other active structured preferences remain. Ordinary supersession preserves history instead.

Scoped chat checks conversation ownership before extraction or retrieval. Conversation
titles derive from their messages, so redaction leaves no separate personal title.
Draft previews retain their original revision and reject stale memory. The resume
review lab accepts synthetic profiles/jobs only; its closed templates preserve
supplied facts. Guards compare structured annotations, not arbitrary prose. Decisions
use transactional version checks and export is blocked until all changes are reviewed.
Preference privacy deletion also removes derived resume review snapshots.

`DELETE /data` removes the tenant and dependent rows through foreign-key cascades. Export includes profile, preference history/sources, conversations, applications/events/notes, feedback/suggestions and all resume reviews. In demo mode the next visit provisions a fresh synthetic identity. Backup deletion/retention is a hosting responsibility outside this local database boundary.

Secrets belong in environment variables or hosting secret stores. `.env`, databases and build artifacts are ignored. Test identifiers are fabricated. Report vulnerabilities privately through GitHub private vulnerability reporting where enabled; no external audit or security certification is claimed.

Career items, their version history and recall documents have tenant ownership and cascading foreign keys. Recall results carry record/version references and source quotations; conversation recall is evidence, never authority. Live extraction additionally rejects unsupported experience claims and item terms without quoted evidence. These guards reduce specific failure modes; mocked tests do not demonstrate complete prompt-injection resistance.

Deleting a career item physically removes its versions and erases the tenant's disposable recall index. The same conservative copied-artifact redaction applies to item and preference deletion. Reindexing reads only surviving owned records. Unrelated career item bodies remain original source records; their copied source quotations/provenance are redacted. Full export includes all item histories, regardless of the current recall limit. Tenant deletion cascades through all new tables. Hosting backups remain the operator's retention responsibility.


Follow-up introductions are a synthetic demo workflow with no external employer, email or calendar delivery. Meetings, requests, events and delivery rows enforce tenant ownership and cascade on tenant deletion. The simulated hiring-team inbox is an owned projection, not employer authentication; only delivered requests appear. Saves and delivery are separate transactions. Recovery reconciles an uncertain response before retrying, with version guards and a partial unique pending-request index.

Unconfirmed follow-up drafts and operation keys use same-tab session storage so reload can reconcile saves. They contain the draft message and are cleared on full data deletion/demo reset. This is not encrypted storage or a cross-device backup. Career memory is not copied automatically into requests; employer responses/no-shows never become candidate dislike. INTRO-05 is only a sanitized user report; no authenticated capture, occurrence time or backend cause is invented.
