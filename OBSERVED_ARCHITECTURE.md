# Observable architecture

2026-11-28. This diagram describes user-facing contracts, not Elip's private implementation. Solid public-documentation edges do not establish the technology behind them.

```mermaid
flowchart TB
  Human[Candidate] --> Public[Public Elip marketing site: observed]
  Public --> Entry[Documented dashboard entry]
  Entry --> Gate[Observed redirect to app origin / Cloudflare 403 in research browser]
  Human -. user reported signed-in session .-> App[Authenticated web app: UI unobserved by agent]
  App -. documented behavior .-> Career[Conversation / resume / career preferences]
  Career -. unknown implementation .-> State[(Server memory and identity: UNKNOWN)]
  Career -. unknown implementation .-> Rank[Retrieval, filtering, ranking: UNKNOWN]
  Jobs[Partner roles + public listings: documented] -. unknown ingestion .-> Rank
  Rank -. documented output .-> Explain[Explained matches + open questions]
  Career -. documented behavior .-> Tailor[Resume tailoring + candidate review]
  Tailor -. approved partner flow .-> Intro[Introduction / resume sharing contract]
  Agent[User-approved AI app] --> OAuth[Elip OAuth: documented]
  OAuth --> MCP[Public MCP address / server card]
  MCP -. documented capability .-> Career
  MCP -. documented search .-> Rank
  MCP -. documented edit/export .-> Tailor
  MCP -. explicitly unavailable .-> NoSend[MCP cannot apply or contact companies]
```

## Evidence-based technology identification

| Component | Evidence | Classification / limit |
|---|---|---|
| Public Elip assets | A loaded script used `/_next/static/chunks/…`. | Observed path; Next.js-style build is an inference. This does not identify the authenticated app. |
| Public Tsenta assets | Loaded chunk paths included `_next` and a `turbopack` filename. | Observed names; consistent with a Next.js build. No private API framework follows from it. |
| App access boundary | Browser received a Cloudflare-branded HTTP 403 page. | Observed for this browser/session; not proof of an Elip application outage or a particular origin host. |
| MCP transport/auth | Public server card declares Streamable HTTP, OAuth2, tools and resources. | Documented public interface, not a live protocol test. |
| Browser instrumentation | Chrome 158, REA 6.10.1, exact-origin CDP target discovery/inspection. | Observed investigation toolchain; not a product dependency. |
| React version, state/query library, database, queues, embeddings, LLM provider, orchestration | No sufficient first-party runtime evidence collected. | Unknown. Do not substitute technologies from this independent repository. |

See [public browser observations](docs/evidence/elip-2026-11-28/public-browser-observations.json) and [access record](docs/evidence/elip-2026-11-28/access-observations.json). No JavaScript bundle reconstruction, source-map recovery, private endpoint probing, cookie reads or authenticated network bodies were used.

## Documented functional boundaries

[Elip's agent page](https://tryelip.ai/agents) and [server card](https://tryelip.ai/.well-known/mcp/server-card.json), accessed 2026-11-28, establish a public MCP address and a resume prerequisite. The stated capabilities include finding/reading jobs, changing preferences and editing/exporting resumes. They explicitly exclude applying or contacting companies. This is not browser WebMCP: a page's experimental `navigator.modelContext` registrations would be a different interface. No such registration is claimed here.

[Candidate questions](https://tryelip.ai/questions), accessed 2026-11-28, distinguish public listings from Elip partner opportunities and describe candidate approval before sharing tailored material. That suggests a functional separation between recommendation, document review and introductions (**inference**). It does not prove separate services, durable workflows, a particular consent schema or a transaction implementation.

## Unknown server architecture

Persistence across visits could use structured memory, conversation summarization, retrieval, or several methods. Observed personalization alone would not distinguish them. Similarly, constrained outputs do not prove pre-filtering: retrieval followed by filtering, reranking or manual curation could produce the same result. Backend components, training signals, corpus refresh guarantees and deletion semantics remain unknown until established through authorized evidence or public technical documentation.
