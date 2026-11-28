# Elip product teardown

Public research: **2026-11-28**. Authorized signed-in observations: **2026-11-29, Asia/Kolkata**. Independent project, with no Elip or Tsenta affiliation. [Scope](docs/INVESTIGATION_SCOPE.md) · [Public evidence](docs/evidence/elip-2026-11-28/README.md) · [Account evidence](docs/evidence/elip-2026-11-29/README.md).

## Findings that change the engineering recommendation

**Observed presentation mismatch:** a fresh request for up to five verified remote opportunities produced **nine visible job cards**. The final assistant response acknowledged showing too many cards and introduced a four-job shortlist. A later, more explicit five-card request returned one new card and the same named role in the answer, so the mismatch did not recur. These two context-dependent requests do not establish a failure frequency or diagnose ranking quality. All nine cards were labelled remote. The actionable issue is consistency between candidate-visible cards and the final verified shortlist. [Request](docs/evidence/elip-2026-11-29/requested-limit.png), [nine-card caption](docs/evidence/elip-2026-11-29/nine-card-count.png), [assistant correction](docs/evidence/elip-2026-11-29/shortlist-correction.png), [UI-COUNT-01](ISSUE_REGISTER.md).

**Observed positive controls:** a temporary remote filter kept two of three existing jobs, excluded the on-site job and left all three visible saved work modes selected. A deliberately saved remote-only selection persisted through reload; the next fresh batch had nine remote-labelled cards. A coached soft company avoidance retained the sole salary-qualified job as a fallback; changing only that preference to an explicit hard exclusion left no recommendation. These are bounded examples of successful behavior, not proof of general constraint enforcement or learned personalization. [Structured observations](datasets/research/account_observations.json).

**Observed uncertainty handling:** an explicit INR 10,000/month minimum led the assistant to exclude unspecified currency/pay and salary ranges whose lower bound was below the threshold. The sole surviving job's displayed remote mode and INR 15,000–20,000 monthly range agree with the linked public listing. Excluded postings were not all independently adjudicated; no salary accuracy rate is claimed. [Detail crop](docs/evidence/elip-2026-11-29/salary-work-type.png), [primary listing](https://unstop.com/o/1803889), accessed 2026-11-29 through public search text.

**Unknown:** population precision, implicit preference weights, complete qualification eligibility, canonical duplicate rate, cohort freshness, cross-login/device retention and resume claim preservation. An existing role draft remaining unconfirmed is evidence of confirmation separation, not evidence of stale active memory. A possible dependent-city reset lacks a verified initial saved baseline and remains suspected. The later verified unsaved-toggle control retained the cities; original settings were restored and reloaded.

## Observable product surfaces

| Surface | Firsthand observation | Limit |
|---|---|---|
| Chat and conversations | Existing master chat, message editor, search results and assistant follow-up; conversation shortcuts visible. | Fresh-thread isolation, deletion and streaming internals not tested. |
| Career preferences | Saved search pane exposes role, employment type, work modes, locations and profile-related criteria; Save/Discard controls. An existing conversational role draft was separate from saved state. | No extraction schema, complete historical memory or server-side representation observed. |
| Search scope | Temporary fixed-cohort remote filtering preserved visible saved modes; durable work-mode edits required Save and survived reload. | Hidden conversational memory and fresh-session behavior unknown. |
| Job recommendations | Dated batches, fit labels, work-mode metadata, detail pages, skills, pay, explanation and external Apply link. | Fit labels are not hiring probabilities; source availability and all claims are not established by a card. |
| Application Tracker | Board/List controls and Saved, Ready to apply, Applied, Interview, Offer, Closed stages. Existing records present. | Read only; no transitions, event history or outcome-learning policy tested. |
| Resumes | Original versions, Tailored tab and a read-only PDF preview. | Existing preview labelled original source; no controlled original-to-tailored fact audit or submission. |
| Persistence | Saved work mode persisted through normal page reload. | Same browser/auth session only; not cross-device or new-login retention. |
| MCP | Public OAuth/server-card capabilities reviewed. | Account MCP not connected; authenticated UI observations used native Computer Use, not REA/CDP. |

## Documented proposition versus observations

Elip describes continuing career context, a small explained set of matches, dealbreaker filtering and reviewed resume tailoring. Public listings are applied to directly; companies hiring through Elip can receive candidate-approved materials. These are vendor descriptions, not independently measured outcomes. [Candidate questions](https://tryelip.ai/questions), [agents](https://tryelip.ai/agents), accessed 2026-11-28.

Tsenta documents discovery, explicit automation controls, application execution, tailoring and tracking. This investigation used its public documentation and public pages, not an authenticated Tsenta account. Elip now has a firsthand-observed tracker: describing tracking as absent or as an established Tsenta advantage would be unsupported. [Comparison](COMPETITIVE_ANALYSIS.md).

## Experimental method and limits

The [14-trial specification](datasets/research/experiments.json) now records partial coverage honestly. The signed-in session supplied two fresh batches (nine cards and one card), fixed-cohort filtering, an explicit soft/hard comparison, a saved-mode reload and read-only surface inspection. Role, skills, stage, seniority and aspiration ranking experiments remain unexecuted. All tests used one existing chat with prior paid-internship context and an unconfirmed role draft; no isolated conversation pair or independently labelled relevance set was available. Do not compute Precision@5 from the number of cards alone.

REA 6.10.1 MCP and Chrome DevTools were used on owned, exact-origin public targets. The earlier isolated-browser 403 and native permission rejection are historical tool/access observations. Approved native Chrome access subsequently worked. No cookies were transferred, debugging access enabled on the signed-in browser, private endpoints probed or applications submitted. Account screenshots and source records stay outside Git; published crops exclude identity, browser chrome, resume facts and record contents. [Evidence transformations](docs/evidence/elip-2026-11-29/screenshot-manifest.json).

## Engineering conclusion

**Inference:** validate and cap the candidate-visible recommendation set before presenting it as verified. If showing exploratory candidates early, label them separately and reconcile the final shortlist. A shared eligibility/evidence contract is a better-supported priority than replacing an unknown ranking algorithm. Temporal memory and outcome feedback remain original integration opportunities; these tests do not show that Elip lacks either. The independent lab already demonstrates those workflows and request-scoped intent with real persisted calculations. [Proposed architecture](PROPOSED_ARCHITECTURE.md), [executed evaluations](EVALUATION_REPORT.md).
