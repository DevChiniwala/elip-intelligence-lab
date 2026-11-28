# Authorized Elip observation supplement

Local date **2026-11-29, Asia/Kolkata**; original UTC timestamps begin on Nov 28. [Scope](../../INVESTIGATION_SCOPE.md) · [Teardown](../../../PRODUCT_TEARDOWN.md) · [Issue register](../../../ISSUE_REGISTER.md) · [Evaluation](../../../EVALUATION_REPORT.md).

Native Computer Use successfully accessed the user's approved signed-in Chrome after earlier permission restrictions. The user left the window idle for controlled tests. No authentication or Cloudflare bypass, cookie transfer, private endpoint probing or signed-in CDP attachment was used. REA MCP/CDP evidence remains limited to the [separate public observations](../elip-2026-11-28/README.md).

## Published evidence

| ID | Exact crop | Meaning |
|---|---|---|
| E-UI-01 | [Nine-card caption](nine-card-count.png) | Fresh batch visibly contains nine jobs. |
| E-UI-02 | [Requested limit](requested-limit.png) | Agent-authored request capped at five, preserving settings. |
| E-UI-03 | [Assistant correction](shortlist-correction.png) | Acknowledges too many cards and introduces four. |
| E-UI-04 | [Temporary scope](temporary-context-modes.png) | All three visible saved modes remain selected after temporary remote filter. |
| E-UI-05 | [Durable mode](durable-remote-mode.png) | Saved remote-only selection visible after reload. |
| E-UI-06 | [Salary/work/type](salary-work-type.png) | Detail evidence for the surviving salary-qualified job. |
| E-UI-07 | [Tracker headers](tracker-stages.png) | Read-only board surface; private record counts masked. Full stage names also observed through accessibility. |
| E-UI-08 | [Follow-up count](followup-card-count.png) | One new card under a five-card cap; modified-prompt follow-up did not reproduce the excess. |

The [manifest](screenshot-manifest.json) lists original/published SHA-256, dimensions, exact crop rectangles and opaque count masks. These are faithful pixel crops, not reconstructed UI or generative edits. Browser chrome, account identity, private records, resume facts and unrelated tabs are excluded. Every published crop was visually inspected. Hashes establish integrity, not product truth.

[Anonymous observation dataset](../../../datasets/research/account_observations.json) · [Access/restoration receipt](account-observations.json) · [Calculated replay](../../../evals/account-observations.json). Raw screenshots, private baseline values and raw conversation records remain outside Git. The dataset contains summarized observations and agent-authored test conditions, not an account export.

## Findings and scope

One fresh search produced nine remote-labelled cards under a five-result request; final assistant shortlist contained four. A later more explicit request returned one new card and one named final role, respecting the cap while flagging uncertain internship pay terms. One fixed-cohort temporary filter preserved visible settings. Explicit minimum-pay uncertainty and soft/hard exclusion were handled distinctly. A saved work-mode update survived same-session reload. These cases do not establish all-profile eligibility, general relevance, ranking weights or cross-device memory.

Original visible work modes and both city selections were restored, saved and verified by reload; diagnostic draft discarded. A pending role draft was never confirmed. Existing tracker/resume records were read only. No applications, messages to employers or resume approvals were sent. The possible saved-city behavior is suspected, with an inconclusive initial baseline; the later unsaved-toggle control retained values.

## Reproduction

```powershell
.venv\Scripts\python.exe scripts/research/audit_account_observations.py
.venv\Scripts\python.exe scripts/research/audit_account_observations.py --check
.venv\Scripts\python.exe -m unittest discover -s scripts/research -p 'test_*.py'
```

These commands reproduce arithmetic and integrity checks offline without account access. Six tests prevent incomplete metadata becoming perfect scores and reject inconsistent observations. Live reproduction requires a normally approved signed-in UI, an observed baseline, the [trial specification](../../../datasets/research/experiments.json), slow sequential requests and restoration. One recorded incident is not a second reproduction, a frequency estimate or evidence of a fixed vendor bug. Controller-inclusive timing bounds must not be labelled server response latency.

The dataset digest uses UTF-8 text normalized to LF line endings so Windows and Linux checkouts agree. Cropped images and retained private originals retain byte-exact SHA-256 digests. A regression test verifies LF/CRLF equality while detecting actual content changes.
