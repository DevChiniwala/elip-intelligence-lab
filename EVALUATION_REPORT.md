# Evaluation report

Updated **2026-11-29**. Vendor UI observations, original prototype tests and synthetic fixtures are separate evidence classes.

## Authorized deep audit

[54-case dataset](datasets/research/deep_memory_audit.json) · [Calculated replay](evals/deep-memory-audit.json) · [Eight sanitized crops](docs/evidence/elip-deep-memory-2026-11-29/README.md).

| Status | Cases | Meaning |
|---|---:|---|
| Pass | 39 | Stated bounded check met; per-case limits remain in the ledger. |
| Fail | 4 | M04/F06 share one location-evidence issue; M13 is city reset; F16 is proposed claim-scope broadening. |
| Inconclusive | 10 | Partial observations or insufficient source/control coverage. |
| Unsupported in inspected UI | 1 | Fresh general-conversation isolation not established. |

These are overlapping cases in one account, not 54 independent experiments or a 39/54 accuracy estimate. Every case includes expected behavior, actual result, evidence references and limitations. Private sources are hashed; raw account content is not published. Export failure was an additional exploratory check, outside the four failed matrix cases.

## Measurements and limits

| Check | Actual observation | Denominator / qualification |
|---|---|---|
| Saved dependent cities | 2 → 0 tags after both saved-mode round trips | Two reproductions; unsaved toggle control retained 2. Original fields restored. |
| City-only false negative | Matching listing treated as unknown in 2 comparisons and another fact probe | One source-adjudicated job; not overall recall or hard-inclusion violation rate. |
| Mode persistence | Save survived reload and second tab; chat identified the new current value | One reversible update plus restoration. Same device; no cross-device claim. |
| Named correction retention | Latest of 3 intents recalled after interruption/workflow/browser recovery | One existing conversation, not proof of a particular memory store. |
| Temporary expiry | 600000 ms validity; expired recap observed after 884615 ms | Current UTC supplied. No expiry-lag/SLA or autonomous ranking claim. |
| Result cap follow-ups | 0 new cards, then 4 older-unseen cards and 4 summaries under cap 5 | Different queries/pools; earlier nine-card incident retained. |
| Remote metadata | 4/4 older-unseen cards labelled remote | UI metadata only; source/complete eligibility not verified. Zero-result denominator stays unknown. |
| Tracker | 1 labelled record, 7 verified manual transitions, no active test card after cleanup | Retained in Closed; separate archival semantics unverified. Existing records preserved. |
| Interview time | Unparseable input rejected; valid value survived reload | One test opportunity; general notes/follow-up controls not established. |
| Resume review | 3 existing versioned previews; 4 proposals; 0 approved | Existing artifacts, no fresh controlled generation. |
| Numeric versus semantic preservation | Same numeric tokens in 3 text-edit pairs; 1 proposed metric-scope broadening | Agent adjudication, not independent human factuality labels. Broader claim truth unknown. |
| PDF export | 3 Chrome download errors; 1 attempt without a download event | Retry explicitly allowed downloads; cause and normal-user prevalence unknown. No security exception used. |
| Keyboard/mobile | Enter/Escape menu worked; 390 px document width at 390×844; all 5 links available | Subset, not complete WCAG or physical-device certification. |

P@5, Recall@10, NDCG@10, all-profile hard-constraint violations, canonical duplicate rate, general explanation faithfulness, true server latency and cross-device retention remain **null**. No independent relevance labels or complete candidate eligibility judgments were supplied. UI observation times include controller delay and must not be repackaged as service latency, averages or p95.

The [Swift primary listing](https://wellfound.com/jobs/3020063-frontend-developer-intern), accessed Nov 29, states Bangalore Urban, in-office work, no sponsorship and a recent repost. These are publisher statements, not independently verified employer availability. Its pay header contains a range, but period was not independently established. The similar Fam/Fampay entries use different LinkedIn/Lever URLs; shared canonical requisition identity was not established. They do not justify a duplicate rate.

## Reproduction and regression

```powershell
.venv\Scripts\python.exe scripts/research/audit_deep_memory.py
.venv\Scripts\python.exe scripts/research/audit_deep_memory.py --check
.venv\Scripts\python.exe -m unittest discover -s scripts/research -p 'test_*.py'
```

The offline replay validates 54 IDs/statuses, evidence references, null unknown metrics and eight image hashes. **Twelve audit tests passed locally**: six existing observation checks plus six new checks. The new checks reject invented evidence, raw fields, duplicate IDs and fabricated perfect scores, and preserve overlapping issue classification and cross-platform hashes. CI runs both replay checks and these tests.

The [synthetic claim-scope fixture](datasets/research/claim_scope_regression.json) is original, contains no candidate facts and reuses the lab's structured claim validator. A faithful rewrite passes; an unchanged number with altered metric/qualifier is detected. This validates supplied structured annotations, not automatic extraction or general semantic understanding of prose.

## Independent prototype verification

The deployed application runtime is unchanged. The prior [quality run](https://github.com/DevChiniwala/elip-intelligence-lab/actions/runs/46188472117) passed 85 tests per database, 94.61% SQLite / 94.37% PostgreSQL coverage, two frontend unit tests, six browser tests and Compose smoke; [Pages](https://github.com/DevChiniwala/elip-intelligence-lab/actions/runs/46188472110) deployed successfully. Those receipts belong to their actual source commit. The final [deep-audit quality run](https://github.com/DevChiniwala/elip-intelligence-lab/actions/runs/46213291931) subsequently passed the same 85-test suites and coverage, twelve audit tests per matrix job, both replays, two unit tests, six browser tests and Compose smoke. [Pages build/deploy](https://github.com/DevChiniwala/elip-intelligence-lab/actions/runs/46213291849) passed; public HTTP 200 was checked afterward. [Exact execution receipt](docs/deep-audit-verification.json).

The original [240-job ranking benchmark](EVALUATION.md) and [deliberately mixed metric fixture](evals/research-metrics.json) are synthetic and engineer-authored. They are not Elip measurements or proof of hiring lift. Live tests used one existing master chat, explicit coached language, mutable public listings and one account; they support the reported examples, not population conclusions.


## INTRO-05: separate user report and original regression fixture

The [follow-up report](datasets/research/followup_introduction_report.json) records three attempts as reported by the user. It is not a firsthand finding, a new 54-case assessment, or evidence of any specific backend constraint. Its product failure rate and verified root cause remain null. No employer introduction was sent during this implementation.

The original lab adds executable follow-up probes: outcome confirmation, eligibility after exactly one interview, three retries/one request, queued-notification isolation, delivery retry, separate acceptance meeting, historical preservation and unchanged career memory. Executed results are displayed by Evaluation Lab and recorded separately from vendor observations. They do not establish a real delivery-provider SLA or reproduce Elip's failure.
