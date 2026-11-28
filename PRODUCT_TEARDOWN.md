# Elip product teardown

Research date: **2026-11-28**. Independent assignment; no affiliation with Elip or Tsenta. [Scope](docs/INVESTIGATION_SCOPE.md) · [Evidence index](docs/evidence/elip-2026-11-28/README.md).

## What the evidence establishes

**Documented:** Elip describes an ongoing career agent: resume plus conversation, preferences that carry across visits, a small daily set of explained matches, dealbreaker filtering and reviewed resume tailoring. Its public FAQ distinguishes companies hiring through Elip from public listings: an approved resume can be sent to the former; candidates apply directly to the latter. This is a more selective proposition than maximizing application volume. These are vendor statements, not independently measured quality. [Candidate questions](https://tryelip.ai/questions), accessed 2026-11-28.

**Observed:** Both public marketing sites loaded in a fresh Chrome browser. REA 6.10.1's actual MCP `list_browser_targets` and `inspect_web_page` calls captured exact-origin public targets; Chrome DevTools and Navigation Timing supplied bounded browser evidence. The sanitized record contains source URLs, timestamps, evidence IDs and limitations. [E-PUBLIC-01/02](docs/evidence/elip-2026-11-28/public-browser-observations.json).

**Observed access limitation:** Normal navigation to the requested chat returned Cloudflare HTTP 403. The documented dashboard entry redirected to `app.tryelip.ai/` and also returned 403. The user subsequently reported signing in through their browser. Native browser inventory showed an Elip window, but Computer Use rejected access to Chrome and Edge. The agent did not obtain an authenticated UI baseline and did not bypass either restriction. [E-ACCESS-01](docs/evidence/elip-2026-11-28/access-observations.json).

**Unknown:** actual recommendation precision, preference persistence, hard-filter behavior, duplicates, salary handling, stale listings and tailoring faithfulness in the signed-in product. No product defect in those areas is confirmed by this investigation. Missing access must not become a claim of missing functionality.

## Product surfaces and observable coverage

| Surface | Publicly documented proposition | Firsthand product result |
|---|---|---|
| Chat/conversations | Resume and conversation establish career context. | Chat management, thread isolation and streaming unobserved. |
| Preference extraction/updates | Preferences persist and later changes affect recommendations. | Extraction schema, confirmation policy, edit UI and retention unobserved. |
| Search/filtering | Dealbreakers affect selection; MCP can search and change preferences. | Filter UI, hard/soft distinction and negative-weight behavior unobserved. |
| Job cards/explanations | Matches connect experience/preferences and identify open questions. | Actual cards, ranking evidence and score calibration unobserved. |
| Application Tracker | Reviewed Elip pages do not establish a complete tracker contract. | Unknown; do not say absent. |
| Resume review/tailoring | The candidate reviews changes before a resume is sent. | Fact/metric preservation and original-vs-tailored diffs untested. |
| Cross-session memory | Public FAQ explicitly describes persistence across conversations. | No session pair was observed. |
| MCP | OAuth-approved job/preference/resume tools; no applications or company contact. | Documentation and server card read; account connector not authorized or invoked. |

Sources: [Elip questions](https://tryelip.ai/questions), [agent documentation](https://tryelip.ai/agents), [server card](https://tryelip.ai/.well-known/mcp/server-card.json). All accessed 2026-11-28. Detailed endpoint names and internal storage are not inferred from this capability list.

## Controlled experiment design

The [experiment fixture](datasets/research/experiments.json) specifies the nine ranking variables plus persistence, temporal updates, duplicates/freshness and resume facts. Before each trial, record the current visible preferences, a source-resume fingerprint retained privately, time, account state and a fixed query. Change one variable; run A → B → A when the interface supports restoration. Use fresh conversations to separate thread context from durable memory. Do not call conversation persistence cross-device durability.

Label the top five before looking at rank changes, using the same candidate intent and a written relevance rubric. Record all returned jobs up to ten with missing-field and explanation evidence labels. If the live corpus changes, report that confounder rather than attributing a difference solely to personalization. Repeat promising observations before opening a confirmed issue. Do not rerun requests rapidly or submit applications.

The homepage's repeating illustrative job carousel is **not** evidence of duplicate live recommendations. A missing salary is **not** evidence of a low salary. An advertised feature is **not** proof of its reliability. A slow page load is **not** chatbot response latency.

## Engineering conclusion

**Inference:** Explicit control over lasting preferences, per-search intent and uncertainty is well aligned with Elip's documented selective, two-sided model. Whether Elip already implements any proposed control remains unknown. The independent lab demonstrates inspectable temporal memory, counterfactual match previews and consent-based outcome learning; this extension adds request-scoped location filters and explicit negative keyword treatment without mutating memory. [Proposed architecture](PROPOSED_ARCHITECTURE.md).

The most useful next evidence is a permitted signed-in baseline and a small repeated preference experiment, not deeper static reverse engineering. [Issue register](ISSUE_REGISTER.md) separates access limitations, test hypotheses and product opportunities; [evaluation report](EVALUATION_REPORT.md) keeps vendor measurements separate from synthetic prototype checks.
