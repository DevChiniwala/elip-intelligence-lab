# Evaluation report

Updated **2026-11-29**. Keep three evidence classes separate: authorized Elip UI observations, independent prototype regressions, and synthetic metric-calculator fixtures. [Original ranking benchmark methodology](EVALUATION.md).

## Authorized Elip observations

Two fresh batches (nine cards, then one card with a more explicit prompt) were observed in one existing master conversation, plus fixed-cohort comparisons and a saved-settings reload. These are different prompts in one account, not an independently replicated failure or a prevalence estimate. The [anonymized dataset](datasets/research/account_observations.json) records limitations and private-source hashes. [Offline replay](evals/account-observations.json) is calculated from that dataset; it is not another live experiment.

| Measure or check | Actual observed result | Denominator / limit |
|---|---|---|
| Requested card cap | At most 5 requested; 9 displayed; final shortlist 4 | One fresh search; excess 4; assistant acknowledged mismatch |
| Follow-up card cap | At most 5 requested; 1 new card and 1 named final role | Modified wording/scope and new batch; mismatch did not recur; internship pay explicitly uncertain |
| Remote-mode metadata compliance | 9/9 rendered cards labelled remote; 0/9 visible work-mode violations | Only the named mode field; one source corroborated, not full eligibility |
| Temporary remote context | 3 existing jobs → 2 retained; on-site job excluded | One fixed cohort; visible saved three-mode selection unchanged |
| Saved-mode retention | Remote-only survived Save and page reload | One same-browser/auth-session change; original state restored/reloaded |
| Explicit salary threshold | 9 candidates → 1 assistant survivor under INR 10,000/month minimum | Survivor corroborated; exclusions not all independently adjudicated |
| Negative strength | Sole salary-qualified job retained under soft avoidance; none under hard exclusion | Explicit coached fixed-cohort pair, not implicit-weight measurement |
| Pending role draft | Not committed; saved role stayed unchanged | Existing draft; not full historical-memory reconstruction |
| Tracker / resume surfaces | Board/List, six stages, original versions and tailored preview observed | Read only; transition reliability and fact preservation untested |
| Precision@5 / Recall@10 / NDCG@10 | Not measured | No independent relevance labels or complete relevant-set judgments |
| All-profile hard constraint violation rate | Not measured | Remote metadata alone does not establish all constraints |
| Canonical duplicate rate / freshness | Not measured | Only one canonical source corroborated; incomplete cohort identity/expiry audit |
| Explanation faithfulness rate | Not measured | One field-level corroboration, no complete claim adjudication |
| New-session/device retention; outdated memory | Not measured | Page reload is not a new authentication session |
| Resume factual preservation | Not measured | No controlled original/draft pair audited |

The independent detail/source check supports the surviving job's remote work mode and advertised INR 15,000–20,000 monthly range. It does not verify employer truthfulness, guaranteed payment or vacancy availability. The canonical page was unreadable to direct web open; primary listing text was returned by public search. [Source](https://unstop.com/o/1803889), accessed 2026-11-29.

## Timing and experiment limits

For the fresh search, first picks were observed within **25,070 ms**, and the completed answer was observed within **153,694 ms** of submission. These are **controller-inclusive observation bounds**, including tool round trips and delayed polling. They are not measured server latency, exact user-perceived response time, averages or p95. The replay intentionally leaves `response_latency_ms` null.

Prior paid-internship instructions, an unconfirmed role draft, one existing master chat, coached scope language and live corpus churn constrain attribution. No fresh-thread, cross-login or cross-device pair was tested. Role, skills, company-stage, seniority and aspiration ranking changes remain unexecuted in the [14-trial ledger](datasets/research/experiments.json). The suspected city behavior lacks an initial saved baseline; a later unsaved control retained tags. Do not count it as a confirmed memory deletion.

The earlier isolated-browser 403/native-tool rejection is a historical access limitation. Approved native Chrome access worked on Nov 29. Public REA/CDP observations and native account observations are separate; no authenticated REA/CDP capture was made. All original visible settings were restored, saved and reloaded. No applications, tracker transitions or resume approvals were submitted.

## Reproduce the recorded calculations

```powershell
.venv\Scripts\python.exe scripts/research/audit_account_observations.py
.venv\Scripts\python.exe scripts/research/audit_account_observations.py --check
.venv\Scripts\python.exe -m unittest discover -s scripts/research -p 'test_*.py'
.venv\Scripts\python.exe scripts/research/evaluate.py
```

The account audit recomputes counts, preserves unmeasured metrics as null and verifies eight cropped-image hashes. Six executed audit tests cover the observed mismatch, narrow-scope claims, unknown/conflicting metadata and inconsistent capture/limit rejection and retention of both the failing incident and passing follow-up. CI runs the replay check and these tests. This is reproducible analysis of retained observations, not an unattended vendor testing tool or proof an Elip issue was fixed.

## Independent prototype checks and deployment

[Quality CI](https://github.com/DevChiniwala/elip-intelligence-lab/actions/runs/46174994695) passed on implementation commit `62ac75e6d3ed6c8616fe183deff8f3fb9fdcc089`: **85 tests per database**, **94.61% SQLite / 94.37% PostgreSQL coverage**, **2 frontend unit tests**, **6 browser tests**, lint, strict types, production build and Docker Compose smoke. CI test times were 17.27s SQLite, 17.33s PostgreSQL and 23.3s browser. [Verification receipt](docs/research-verification.json).

[Pages build/deploy](https://github.com/DevChiniwala/elip-intelligence-lab/actions/runs/46174994746) passed for that implementation. A public-URL full workflow passed (**1 passed; displayed 1.1m**); desktop and 390×844 scoped-search checks recorded no page errors or horizontal overflow. These checks establish the original prototype's behavior, not Elip's quality. This account-research update changes reports, offline fixtures and CI checks; the deployed app runtime is unchanged.

The backend tests include temporal history, independent-session retention, CAS conflict protection, preview isolation/staleness, deletion, tenant scope, application rollback/idempotency, consent-based feedback, provider failure and prompt-injection boundaries. Provider errors are mocked; no paid-model reliability benchmark is claimed.

## Synthetic measurement fixtures

[Research metrics](evals/research-metrics.json) come from agent-authored deliberately mixed fixtures, **not Elip**: P@5 0.60 (five labelled slots), known hard violation rate 0.25 (one/four assessable), unknown evidence 0.20 (one/five), preference adherence 0.75 (three/four), duplicate rate 0.20 (one/five repeated identity), evidence support 0.8333 (five/six adjudicated claims; two unknown). One known-expired and one older-than-30-days record test freshness arithmetic.

The faithful structured resume fixture passes; an inflated variant changes role, value and qualifier, and all three differences are detected. These are supplied structured facts without independent human adjudication, not semantic factuality evaluation of generated resumes.

The separate [lab benchmark](EVALUATION.md) compares lexical, hybrid+constraints and temporal-personalized ranking on a 240-job synthetic corpus and one query. Its labels, clock, metrics and trade-offs are documented. No synthetic improvement is attributed to Elip, causal hiring lift or population ranking quality.

## Rules for subsequent live measurements

Define relevance before examining rank changes; use independent judgments and fixed source snapshots where possible. P@K requires K labelled results. Report missing evidence separately from known violations. Compare canonical requisitions/apply URLs, not titles alone. Adjudicate factual explanation claims individually against the source profile and posting. Old does not mean expired; an estimated live badge does not prove availability. Repeat the observed card-count case before estimating prevalence or claiming reproducibility across accounts.


## Final research-release CI receipt

The research scripts and fixtures were then verified on `07aafd2520df79b4bf0e89b263b171a9ae1f8c8d`. [Quality CI](https://github.com/DevChiniwala/elip-intelligence-lab/actions/runs/46188472117) passed both 85-test database suites (94.61% SQLite / 94.37% PostgreSQL), all six audit tests in each matrix job, two frontend unit tests, six browser tests and Compose smoke. [Pages build/deploy](https://github.com/DevChiniwala/elip-intelligence-lab/actions/runs/46188472110) passed; public HTTP 200 was checked afterward. The earlier CRLF/LF digest failure and its regression fix remain recorded, rather than hidden. [Execution receipt](docs/account-research-verification.json). These are prototype/fixture checks, not additional vendor experiments.
