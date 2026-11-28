# Evaluation report

Date: **2026-11-28**. Separate vendor evidence, original prototype checks and synthetic metric-calculator fixtures. [Methodology for the existing lab ranking benchmark](EVALUATION.md).

## Authenticated Elip measurements

| Measure | Executed samples | Result |
|---|---:|---|
| Precision@5 / relevance | 0 cohorts | Not measured |
| Hard constraint violations / unknown evidence | 0 cohorts | Not measured |
| Preference adherence / negative-weight effect | 0 paired experiments | Not measured |
| Duplicate recommendations | 0 cohorts | Not measured |
| Explanation faithfulness | 0 adjudicated claims | Not measured |
| Chat/recommendation latency | 0 requests | Not measured |
| Job freshness / expiration | 0 recommendations | Not measured |
| Cross-session retention / outdated preferences | 0 session pairs | Not measured |
| Resume facts and performance metrics | 0 tailored drafts | Not measured |

The research browser hit Cloudflare 403 on both supplied entry paths. The user reported successful manual login; the native browser tool still denied permission. These are access/tool observations, not recommendation-quality findings. No rates are zero or perfect simply because the product was inaccessible. The [experiment plan](datasets/research/experiments.json) preserves every unexecuted trial as such.

## Public browser observations

REA 6.10.1 MCP target discovery and passive inspection were executed for public Elip and Tsenta pages. A fresh Chrome 158 context recorded navigation timing and DOM/script metadata. [Sanitized records](docs/evidence/elip-2026-11-28/public-browser-observations.json) include timestamps and REA evidence identities. Each page has one sample. Load times include different assets and cache/network conditions; they must not be used to rank product performance or stand in for response latency. Raw captures remain outside Git.

## Independent prototype regression checks

The updated local SQLite backend suite executed **85 tests**, all passing, with **94.61% statement coverage**, in **28.52 seconds**. This includes temporary search isolation, intersection with saved hard constraints, whole-token negative matching, bounded/reversible soft adjustments, explicit hard exclusion, actual-field evidence references, context validation, historical application context, absent-data metrics and structured resume fact changes. Provider errors remain mocked; no live LLM reliability benchmark is claimed.

Frontend lint, strict type checking, two unit tests and the production Next.js build passed. The updated production browser suite passed **six tests in 36.2 seconds**, including seven-route WCAG A/AA checks, mobile navigation, rollback and temporary search isolation. CI/deployment receipts are recorded in [docs/VERIFICATION.md](docs/VERIFICATION.md) when completed; prior public-site verification must not be confused with validation of this extension.

## Published independent prototype

[Quality CI](https://github.com/DevChiniwala/elip-intelligence-lab/actions/runs/46174994695) passed on `62ac75e6d3ed6c8616fe183deff8f3fb9fdcc089`: **85 tests per database**, **94.61% SQLite / 94.37% PostgreSQL coverage**, **2 unit tests**, **6 browser tests** and Docker Compose smoke. [Pages build/deploy](https://github.com/DevChiniwala/elip-intelligence-lab/actions/runs/46174994746) passed. The updated full workflow passed against the public site (**1 passed; displayed 1.1m**). Live search controls were separately checked at desktop and 390×844, without horizontal overflow, page errors or HTTP API requests. [Machine-readable receipt](docs/research-verification.json).

## Synthetic measurement fixtures: deliberately include failures

`python scripts/research/evaluate.py` executed [the original five-slot fixture](datasets/research/synthetic_observations.json) and wrote [evals/research-metrics.json](evals/research-metrics.json). These labels were authored by the coding agent without independent human adjudication, to test metric arithmetic, **not collected from Elip or generated as proof of product improvement**.

| Metric | Actual fixture result | Denominator |
|---|---:|---|
| Precision@5 | 0.60 | Five relevance-labelled slots |
| Known hard constraint violation rate | 0.25 | One failing job / four assessable jobs |
| Unknown hard constraint evidence | 0.20 | One unknown job / five returned slots |
| Preference adherence | 0.75 | Three passes / four assessable jobs |
| Duplicate recommendation rate | 0.20 | One repeated canonical identity / five slots |
| Explanation evidence support | 0.8333 | Five supported / six adjudicated claims; two additional unknown claims |
| Known expired / older than 30 days | 1 / 1 | Five slots / four known posting dates respectively |

The faithful structured resume fixture passes. An intentionally inflated variant changes the role, value and qualifier; all three differences are detected. This checks already annotated facts, not semantic equivalence, entity extraction or the quality of Elip's tailoring.

## Measurement rules for the next live session

P@K is defined only when K results have relevance judgments; insufficient or unknown labels yield null. Hard violation rate uses jobs with an assessable aggregate hard-constraint verdict; report unknown evidence separately. A known violation remains a violation even if another field is missing. Canonical identity should prioritize an employer requisition/apply URL over title text, stripping tracking parameters without merging distinct locations/requisitions.

For explanation support, adjudicate individual factual claims against visible job/source-profile evidence and count unsupported vs unknown separately. Freshness means posting age and independently known expiration; old is not automatically closed. Measure response latency from submitted UI action to completed recommendations, recording streaming/timeout state. Never substitute page navigation timing.

Use one changed variable, fixed profile and written intent, A → B → A restoration, top-five judgments and up-to-ten job snapshots. Record corpus churn and conversation context. One account and a small cohort cannot establish causal hiring lift or identify a proprietary ranking algorithm. Repeat failures before promoting a hypothesis to a confirmed issue.
