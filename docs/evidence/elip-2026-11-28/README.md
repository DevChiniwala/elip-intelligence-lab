# Sanitized investigation evidence

Public-source research on 2026-11-28. **No authenticated Elip recommendation experiment has been executed.** The user reported login, but browser permissions remained unavailable. [Scope](../../INVESTIGATION_SCOPE.md) · [Teardown](../../../PRODUCT_TEARDOWN.md) · [Issue register](../../../ISSUE_REGISTER.md).

| ID | Artifact | Classification |
|---|---|---|
| E-TOOL-01 | [REA readiness](rea-readiness.json) | Observed install, actual stdio MCP inventory/calls, restricted options |
| E-PUBLIC-01/02 | [Public browser observations](public-browser-observations.json) | Observed public metadata, with REA evidence identities |
| E-ACCESS-01 | [Access observations](access-observations.json) | 403 / native-tool permission rejection, not product quality |
| Sources | [Source index](sources.json) | Vendor documentation, not runtime verification |
| Planned trials | [Experiments](../../../datasets/research/experiments.json) | Prepared/unexecuted; null before/after/metrics |
| Synthetic metrics | [Executed artifact](../../../evals/research-metrics.json) | Original deliberately mixed-quality fixtures |

Only heading crops are published: [Elip](e-public-01-heading.png), [Tsenta](e-public-02-heading.png), [access block](access-block-heading.png). The block crop excludes IP, Ray ID and browser chrome. No profiles, HARs, credentials, account pages, resumes, private messages, source maps or downloaded proprietary assets are included.

Raw REA public captures remain outside Git. Summaries omit analytics identifiers and third-party resource paths. REA IDs identify retained original records; these sanitized projections are not substitutes for full raw Evidence. An artifact digest establishes integrity, not truth of a product claim.

## Reproduction

Install web dependencies from the lockfile. Install the reviewed tool separately using `npm install --prefix <tools-directory> --ignore-scripts --omit=optional rea-agents@6.10.1`. Use a supported Node release (recorded: 22.23.4) and an existing Chrome. No native analysis provider, proxy, global registration or paid key is required.

```powershell
. D:\OpenSource\Enter-OpenSource.ps1
Set-Location D:\OpenSource\repositories\elip-intelligence-lab
$env:REA_PACKAGE_ROOT = 'D:\OpenSource\toolchains\rea-observer\node_modules\rea-agents'
$env:REA_NODE = 'D:\OpenSource\toolchains\rea-observer\node-runtime\node.exe'
$env:CHROME_EXECUTABLE = 'C:\Program Files\Google\Chrome\Application\chrome.exe'
$env:PRIVATE_EVIDENCE_DIR = 'D:\OpenSource\reviews\elip-investigation-private'
& $env:REA_NODE scripts/research/observe-public.mjs
.venv\Scripts\python.exe scripts/research/evaluate.py
```

The observer opens an empty browser, permits two public origins, verifies its owned target, disables source/storage/body/text extras and closes owned resources. Do not attach a signed-in profile. Reproduction overwrites the receipt with fresh observations; pages/timing may change. This is not an authenticated experiment runner.

Signed-in trials require normal approved UI access and the prepared specification. Keep account baselines/drafts private, restore reversible changes through the UI, and stop on access/rate limits. Manually review sanitized records before publication; raw tool output is not automatically safe.
