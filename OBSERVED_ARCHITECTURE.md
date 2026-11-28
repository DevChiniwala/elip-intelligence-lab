# Observable architecture

Evidence window: **2026-11-28–29**. This is a functional map of visible surfaces and documented boundaries. It is not recovered server architecture. [Public evidence](docs/evidence/elip-2026-11-28/README.md) · [Authorized UI evidence](docs/evidence/elip-2026-11-29/README.md).

```mermaid
flowchart TB
  Human[Authorized candidate] --> Public[Public Elip site: observed]
  Public --> Entry[Documented dashboard entry]
  Entry --> App[Signed-in Chrome app: observed Nov 29]
  App --> Chat[Master chat / messages / result batches]
  App --> Settings[Saved search / Save and Discard]
  Chat --> Draft[Conversational role draft: observed, unconfirmed]
  Settings --> Reload[Saved work mode survives same-session reload]
  Chat --> Picks[Dated picks / fit labels / job details]
  Picks --> Explain[Pay / work mode / skills / Elip take]
  Picks --> External[Visible external Apply link: not followed to submit]
  App --> Tracker[Board and List / six visible stages: read only]
  App --> Resumes[Original versions / tailored preview: read only]
  Chat -. unknown implementation .-> Server[Server identity / memory / orchestration: UNKNOWN]
  Settings -. unknown implementation .-> Server
  Server -. unknown retrieval and ranking .-> Picks
  Sources[Partner and public jobs: documented] -. unknown ingestion .-> Server
  Agent[User-approved AI app] --> OAuth[OAuth / public MCP: documented]
  OAuth -. documented tools .-> Server
  OAuth -. explicitly unavailable .-> Boundary[MCP cannot apply or contact companies]
```

## Observable boundaries

| Boundary | Evidence | What it does not establish |
|---|---|---|
| Conversation vs saved settings | Existing role draft was not the saved role; tests explicitly left it unconfirmed. | Full extraction contract, memory versioning or all implicit writes. |
| Temporary vs lasting intent | Remote-only filter of a fixed three-job cohort retained two; saved work modes stayed unchanged. A separate explicit Save persisted remote-only through reload. | Hidden memory isolation, retention across login/device or universal scope correctness. |
| Candidate pool vs final shortlist | One request capped at five rendered nine cards; assistant introduced four and acknowledged the discrepancy. A more explicit follow-up returned one card and one named role. | Retrieval cutoff, tool schema, model prompt, backend race or any particular root cause. |
| Job evidence | Detail page exposed pay/work/type, fit explanation, skill checklist and a public source link. One listing was publicly corroborated. | Ground truth for every qualification or all recommendations. |
| Applications | Tracker exposes Board/List and six stages. Existing records not modified. | Transition validation, event sourcing, deduplication, feedback learning or automatic updates. |
| Resume workflow | Original versions and a tailored preview are visible. | Whether every edit preserves numeric claims; no controlled paired audit. |

## Technology identification

Public Elip assets used `/_next/static/chunks/` paths; public Tsenta assets included `_next` and a turbopack filename. These observations are consistent with Next.js-style builds, an **inference** about public assets only. They do not establish the authenticated application's framework/version, state library or API technology. The app's normal navigation visibly uses the chat and inbox surfaces plus query-selected panes. URL shape does not prove a particular router implementation.

Chrome 158 and REA 6.10.1 describe the research toolchain, not Elip dependencies. Public server-card metadata declares Streamable HTTP, OAuth2 and job/preference/resume capabilities. This is a documented public interface, not an authenticated protocol test. [Agents](https://tryelip.ai/agents), [server card](https://tryelip.ai/.well-known/mcp/server-card.json), accessed 2026-11-28.

React version, backend language/framework, database, vector store, embeddings, LLM provider, queues, ranking weights, training policy and deployment topology remain **unknown**. A successful remote filter could arise from several implementations. A persisted UI value does not distinguish structured memory from other persistence methods. No proprietary source maps, bundles, tokens, browser storage or authenticated network bodies were extracted.

## Access chronology and instrumentation

The Nov 28 isolated research browser received Cloudflare 403 and native tool permission was initially unavailable. The user then approved access and left Chrome idle. On Nov 29 local time, native Computer Use read and operated the authorized account successfully. The existing signed-in Chrome had no exposed CDP debugging port; it was neither restarted with one nor attached to REA. Public CDP/REA observations and authenticated native observations are different evidence channels. Historical access records remain intact and are superseded only as to current native availability.

The public FAQ distinguishes partner introductions from public-listing applications and describes candidate review before sharing. This suggests separate recommendation, document-review and introduction responsibilities (**inference**), not separate microservices or known transaction boundaries. [Candidate questions](https://tryelip.ai/questions), accessed 2026-11-28.
