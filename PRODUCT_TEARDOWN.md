# Elip product teardown

Updated **2026-11-29** after a user-authorized, memory-focused Playwright audit in visible Chrome. Independent research; no affiliation with Elip or Tsenta. [Scope](docs/INVESTIGATION_SCOPE.md) · [54-case ledger](datasets/research/deep_memory_audit.json) · [Sanitized evidence](docs/evidence/elip-deep-memory-2026-11-29/README.md).

## What I liked most

**Observed product strength: per-change resume review.** The existing tailoring task displayed four proposed changes, each with “Yours” versus “Suggested” and a Keep mine/Apply decision. Zero changes were approved during this audit. This gives the candidate a concrete chance to catch a bad rewrite before accepting it. The source preview staying unchanged while proposals await review is expected; it is not evidence of a disconnected tailoring backend. [Controls](docs/evidence/elip-deep-memory-2026-11-29/per-change-review-controls.png), [four unreviewed changes](docs/evidence/elip-deep-memory-2026-11-29/four-changes-unreviewed.png).

**Observed memory strength: current intent was separated from old context.** A named temporary comparison was corrected from backend work to AI infrastructure to frontend infrastructure. Elip recalled the latest correction after a technical aside, navigation and browser recovery, while keeping the saved frontend role separate. A manually saved work-mode change superseded the old transcript value; after restoration, the chat reported the restored modes. An explicitly time-bounded instruction was described as expired after more than fourteen minutes, with current UTC supplied in the probe.

These are useful bounded behaviors in one account. They do not establish Elip's internal storage, autonomous expiry enforcement or general personalization accuracy.

## What failed or needs attention

| Finding | Observed result | Evidence and limit |
|---|---|---|
| CITY-01: dependent city reset | Starting from two saved city tags, Save remote-only → reload → re-enable hybrid/on-site produced zero tags in both repetitions. An unsaved toggle cycle retained both. | [Before, values masked](docs/evidence/elip-deep-memory-2026-11-29/city-baseline-redacted.png), [after](docs/evidence/elip-deep-memory-2026-11-29/cities-after-saved-roundtrip.png). Reset behavior confirmed; intended policy/storage mechanism unknown. |
| LOC-02: location evidence lost in chat filtering | Two city-only comparisons excluded Swift because the office city was “unknown”; a third fact probe also said unknown. Elip's detail header states Bengaluru. | [Header](docs/evidence/elip-deep-memory-2026-11-29/swift-job-location.png), [answer](docs/evidence/elip-deep-memory-2026-11-29/city-filter-false-unknown.png). The [primary listing](https://wellfound.com/jobs/3020063-frontend-developer-intern), accessed Nov 29, states Bangalore Urban and an in-office internship. |
| CLAIM-03: proposed metric-scope broadening | One unapproved rewrite broadened a retrieval-latency claim into a pipeline-latency claim while retaining its number. | Private before/after evidence is hashed in the ledger; no resume facts published. This demonstrates a source-support gap, not proof the broader claim is false or was sent. |
| EXPORT-04: controlled-browser download failure | Three downloads showed Chrome's “Failed - Download error,” including retry with downloads explicitly enabled; another attempt produced no download event. | [Native status crop](docs/evidence/elip-deep-memory-2026-11-29/browser-download-error.png). Repeatable in this session; browser/product cause and wider prevalence unconfirmed. |

The earlier five-request/nine-card inconsistency remains recorded. It did not recur in the later searches: one refresh returned zero new jobs, and an older-unseen follow-up returned four remote cards with four corresponding summaries. Different prompts and changing corpus state do not support a failure-frequency estimate. [Issue register](ISSUE_REGISTER.md).

## How memory appears to work from outside

Three observable layers explain the tested behavior:

1. **Saved search state:** explicit role, skills, work modes, locations, pay and company controls, with Save/Discard. Values survived reload, another tab and normal browser/profile use.
2. **Conversation context and proposed changes:** temporary comparisons, corrections and an existing unconfirmed role draft were distinguishable from saved settings. Scope and time limits were reasoned about in replies.
3. **Job evidence used for recommendations:** cards, detail metadata and chat explanations do not always agree. Conservative “unknown” treatment still causes a false negative when already available location evidence is lost.

This is a functional model, not recovered architecture. Structured records, transcript retrieval, summaries, vector memory and tool calls could be combined in several ways. The audit cannot identify which implementation Elip uses. Stored preference provenance, valid/transaction time, deletion semantics, implicit ranking adjustments and historical reconstruction remain unknown. [Architecture](OBSERVED_ARCHITECTURE.md).

## Coverage and account state

The ledger records **39 pass, 4 fail, 10 inconclusive, 1 unsupported** across 54 overlapping cases. Four failed cases correspond to three issue clusters, not four independent bugs. Missing general-thread controls, incomplete canonical identity, unadjudicated qualifications and lack of a fresh controlled tailoring run remain visible limitations. These counts are not a model accuracy score. [Evaluation](EVALUATION_REPORT.md).

One labelled manual test opportunity exercised seven stage changes, valid/invalid time entry, Board/List consistency and reopening. It is now retained in the collapsed **Closed** column; no separate archive control was established. Existing application records were preserved. All compared preference fields were restored, saved and checked; no resume changes were approved and no employer applications or messages were submitted.

## Engineering priorities

**Proposals:** preserve inactive dependent preferences or explicitly explain resets; give chat filtering the same normalized field evidence as the job detail; validate measurement scope as well as numbers in resume rewrites; investigate browser export failures with an ordinary supported-browser comparison. Then expose preference provenance and a before/after match preview progressively. These recommendations extend already observed strengths rather than assuming Elip lacks memory, tracking or review controls. [Original implementation](PROPOSED_ARCHITECTURE.md).


## Follow-up introductions: user-reported supplement

The user supplied INTRO-05: three generic saving errors when requesting another meeting after a previous interview time had passed. It directly concerns candidate–employer continuity, but was not independently reproduced in this investigation. Exact error text, actual meeting outcome, occurrence time and backend save status remain unknown. The 54-case audit totals stay unchanged. [Issue details](ISSUE_REGISTER.md#intro-05--follow-up-introduction-request-fails-user-report).

The independent lab demonstrates a follow-up after one confirmed interview, preserving meetings and separating saved requests from notification delivery. A passed time prompts outcome confirmation. Idempotency and status reconciliation address retries whose UI response may be misleading. [Implementation design](docs/INTRODUCTIONS.md). This does not diagnose Elip's private implementation.
