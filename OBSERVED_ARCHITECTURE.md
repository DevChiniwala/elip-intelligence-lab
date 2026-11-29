# Observable architecture

Updated **2026-11-29**. Public documentation and authorized UI behavior establish functional boundaries, not private server components. [Evidence](docs/evidence/elip-deep-memory-2026-11-29/README.md).

```mermaid
flowchart TB
  Candidate[Authorized candidate] --> Chrome[Visible Chrome controlled by Playwright]
  Chrome --> Chat[Master chat / task conversations]
  Chrome --> Settings[Saved search / Save / Discard]
  Settings --> Persist[Observed reload and second-tab persistence]
  Chat --> Context[Named comparisons / corrections / explicit time scope]
  Chat --> Draft[Existing unconfirmed role draft]
  Settings -. implementation unknown .-> Memory[Server identity and career memory: UNKNOWN]
  Context -. implementation unknown .-> Memory
  Draft -. confirmation policy partly observed .-> Memory
  Memory -. retrieval and ranking unknown .-> Cards[Job batches / detail metadata]
  Cards --> Explanation[Chat filtering and explanations]
  Cards -. observed city disagreement .-> Explanation
  Chrome --> Tracker[Board/List / manual updates / seven test transitions]
  Tracker -. persistence observed, event schema unknown .-> Store[Application backend: UNKNOWN]
  Chrome --> Resume[Original/reviewed versions / tailoring proposals]
  Resume --> Review[Four before-after decisions / none approved]
  Resume --> Export[PDF preview readable / controlled downloads failed]
  MCP[Public OAuth MCP contract: documented] -. search, preferences, resumes .-> Memory
  MCP -. documented boundary .-> Boundary[No MCP applications or company contact]
```

## Evidence-supported boundaries

| Boundary | Observation | Unknown |
|---|---|---|
| Saved settings vs conversation | Request-only instructions did not alter compared controls. A saved mode update overrode old transcript state in replies. | Hidden latent preferences, persistence implementation and extraction schema. |
| Corrections vs history | Latest of three named comparison intents recalled after interruption and navigation. | Structured supersession, full historical reconstruction or bitemporal storage. |
| Temporary scope | Ten-minute preference acknowledged; after 884615 ms a recap treated it as expired when supplied current UTC. | Autonomous expiry execution and whether rankings use a stored validity interval. |
| Dependent fields | Two saved-mode round trips removed visible city tags; an unsaved toggle cycle retained them. | Server clearing versus client rehydration, intended reset policy or exact write payload. |
| Job evidence | Job header location and primary listing contradicted repeated chat claims of unknown city. | Data normalization, tool response shape, caching, retrieval, prompts and model provider. |
| Tracker | One manual test record persisted; seven forward/backward/closed transitions worked; invalid time text rejected. | Transactions, idempotency keys, complete event history and outcome-learning policy. |
| Resume review | Three versioned previews and four pending before/after proposals inspected; unchanged source preview until decisions. | Full generation quality, factuality across users and export failure cause. |

## Technologies and access

Public assets previously used Next.js-style paths; that is evidence about public asset naming, not proof of the authenticated app's framework/version or server stack. The authenticated DOM exposes accessible groups, menus, dialogs, test IDs and draggable announcements. Those observations do not identify its database, embedding store, LLM, queues or ranking weights.

REA 6.10.1 MCP and CDP observations remain **public-only**. The isolated headless Playwright session received 403; a separate visible installed Chrome profile allowed normal user sign-in. No cookies were transferred, hidden endpoints called or auth controls bypassed. Native Computer Use was used only to close the orphaned owned browser after a tool connection reset, then Playwright reopened the same dedicated profile. Product test evidence came through Playwright. The user's other Chrome window was left untouched.

The [public agent documentation](https://tryelip.ai/agents) and [server card](https://tryelip.ai/.well-known/mcp/server-card.json), accessed Nov 28, document OAuth/Streamable HTTP job, preference and resume capabilities, excluding company contact/application submission. No authenticated MCP protocol test was performed. The [candidate FAQ](https://tryelip.ai/questions) distinguishes partner introductions from public listings; that supports a functional consent boundary, not a microservice diagram.


## User-reported follow-up failure: architecture remains unknown

INTRO-05 describes a reported repeated saving error after an earlier interview time had passed. This investigation did not independently inspect that flow or establish whether any request was saved. Request uniqueness, stale client state, transition validation and notification processing remain hypotheses. The separate request/meeting/outbox design belongs to the original lab, not an observation of Elip's internals.
