# Deep memory audit evidence

Authorized product investigation on **2026-11-29, Asia/Kolkata**. [Scope](../../INVESTIGATION_SCOPE.md) · [Teardown](../../../PRODUCT_TEARDOWN.md) · [54-case dataset](../../../datasets/research/deep_memory_audit.json) · [Replay](../../../evals/deep-memory-audit.json).

The account was accessed through **Playwright in visible installed Chrome**, using a dedicated profile and normal user sign-in. The original headless session remained separate. No cookie transfer, auth bypass, hidden endpoint, raw authenticated network capture or employer submission was used. Native Computer Use only closed the orphaned owned browser after a tool reset; it was not substituted for Playwright product test observations.

## Results and privacy

The assessed ledger records **39 pass, 4 fail, 10 inconclusive, 1 unsupported**. Cases overlap: four failures correspond to three issue clusters. Counts are not independent accuracy measurements. An additional export check recorded three native download errors; product/browser cause remains unconfirmed.

Raw screenshots, baseline values, original/reviewed resume text layers and transcripts remain outside Git. Published observations are explicitly written projections. Exact source hashes support traceability without disclosing personal data. The [manifest](screenshot-manifest.json) records pixel rectangles, opaque masks and original/published hashes. All eight public crops were visually inspected; no generative edits or reconstructed UI were used.

| ID | Artifact | Meaning |
|---|---|---|
| DEEP-S01 | [Baseline city controls](city-baseline-redacted.png) | Two tags present; country/city values masked. |
| DEEP-S02 | [After saved round trip](cities-after-saved-roundtrip.png) | Re-enabled modes with an empty city selector. |
| DEEP-S03 | [Restored modes](restored-modes.png) | Original modes restored; field comparison also checked tags/scalars/currency. |
| DEEP-S04 | [Job location](swift-job-location.png) | Public job header explicitly states Bengaluru. |
| DEEP-S05 | [Filter answer](city-filter-false-unknown.png) | Chat says the same job's city is unstated. |
| DEEP-S06 | [Per-change controls](per-change-review-controls.png) | Local resume-edit decisions; none clicked during audit. |
| DEEP-S07 | [Unreviewed changes](four-changes-unreviewed.png) | Four proposals, zero reviewed. Resume content excluded. |
| DEEP-S08 | [Download error](browser-download-error.png) | Native browser error text only; filename/source URL omitted. |

The linked [primary job source](https://wellfound.com/jobs/3020063-frontend-developer-intern), accessed Nov 29, supports the city/in-office comparison. Source claims are not employer-availability verification. Similar listings with different source URLs remain possible duplicates, not confirmed canonical duplicates.

## Account cleanup and limits

All compared saved preference fields match the private baseline. One clearly labelled manual QA opportunity exercised seven transitions and is now in the collapsed **Closed** column. A separate archive control was not established; it was not permanently deleted. Existing application records were preserved. No resume edit, application or employer message was approved/sent. Audit messages remain in chat.

Expiry was checked after 884615 ms of real elapsed time with the current UTC provided; it was not simulated with a changed clock. The recap correctly identified expiry, but no backend scheduling or ranking guarantee follows. General relevance, source-complete eligibility, cross-device retention, canonical duplicate rate and true server latency remain unmeasured. Existing versioned resume previews and pending edits were reviewed; a fresh controlled generation run was not performed.

```powershell
.venv\Scripts\python.exe scripts/research/audit_deep_memory.py --check
.venv\Scripts\python.exe -m unittest discover -s scripts/research -p 'test_*.py'
```

These commands validate/replay sanitized observations and independent synthetic checks offline. They do not execute vendor experiments. The synthetic scope fixture contains no candidate facts and demonstrates that unchanged numbers can still describe a changed metric. Text digests normalize LF line endings; image hashes remain byte-exact. Live reproduction requires normal authorized access, an observed baseline, one ordinary request at a time and restoration through supported UI.
