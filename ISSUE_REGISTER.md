# Issue register

2026-11-28. **Confirmed Elip personalization defects: none established.** The signed-in baseline is blocked by investigation access. Do not convert this register's hypotheses into bug claims. Priorities below are proposed triage priorities, not an Elip commitment.

## ACCESS-01 — authenticated experiments unavailable

- **Type:** confirmed investigation limitation; not a confirmed product defect. **Priority:** P0 prerequisite for this assignment.
- **Reproduction:** normally open the supplied chat URL in the isolated research browser; separately follow the public dashboard entry. Observe HTTP 403. The user then signs in normally; attempt permitted Computer Use access to the Elip browser window.
- **Expected:** a permitted signed-in UI baseline can be observed. **Actual:** Cloudflare block in the isolated browser; native browser tool rejects Chrome/Edge permission. No account content captured.
- **Evidence:** [access observations](docs/evidence/elip-2026-11-28/access-observations.json), cropped [block heading](docs/evidence/elip-2026-11-28/access-block-heading.png). User-reported login is recorded as a report, not firsthand access.
- **User impact:** unknown for normal Elip users; the requester can reportedly sign in. **Business impact:** this investigation cannot establish personalization quality.
- **Root cause:** unknown for the Cloudflare response; native permission rejection belongs to the research tool. No diagnosis of Elip auth or ranking.
- **Resolution:** obtain an approved normal browser connection or authorized disposable product session. Do not bypass bot protection or transfer cookies.
- **Trade-off:** lower experimental coverage now preserves the authorized boundary.
- **Regression check / success metric:** permitted UI read succeeds and a baseline observation is recorded without secrets; one baseline, no bypass.

## OPP-MEM-01 — inspectable temporal career memory

- **Type:** product opportunity; current availability unknown. **Priority:** proposed P1.
- **Validation steps:** record the current remote preference; clearly change it to remote or Bengaluru; inspect confirmation, source and history; open a fresh conversation; inspect the effective preference. Restore the baseline normally if supported.
- **Expected:** explain what changed, preserve unrelated preferences and make active vs historical values clear. **Actual:** untested. Public docs already promise persistence and updates.
- **Evidence:** [Elip questions](https://tryelip.ai/questions), accessed 2026-11-28; no failing UI trace.
- **User/business impact:** potential reduction in repeated corrections and trust loss; not measured.
- **Possible root cause if a failure is reproduced:** stale retrieval or unresolved contradictory values are candidates, not established internals.
- **Proposal:** versioned valid/transaction time, explicit supersession, provenance, optimistic revision checks and restore as a new event.
- **Trade-offs:** source-data retention/privacy, more complex temporal queries and migration costs.
- **Regression / success metric:** A → B → fresh session yields B; historical query yields A; unrelated preferences unchanged; zero expired/deleted hard constraints influencing test rankings.

## OPP-CTX-02 — lasting memory versus temporary search intent

- **Type:** opportunity and test hypothesis, not observed leakage. **Priority:** proposed P1.
- **Validation steps:** record durable remote-only state; ask for a one-search Bengaluru comparison without saving; check state before/after; return to the baseline query in a fresh thread. Change only scope/location.
- **Expected:** temporary instructions do not silently replace lasting constraints; an incompatible temporary request produces a conflict or explicit preview. **Actual:** untested in Elip.
- **Evidence:** documented preference-changing/search capability [agent page](https://tryelip.ai/agents); no evidence of a bug.
- **User/business impact:** potential avoidance of irrelevant recommendations and accidental profile drift.
- **Possible root cause if reproduced:** conflating conversational context with durable preference writes; unknown today.
- **Proposal:** typed request-scoped context, intersecting saved hard constraints; explicit preview/confirmation for lasting changes. Negative keywords expose soft penalties vs hard exclusions.
- **Trade-offs:** users may expect temporary context to override history; explain the conflict rather than guessing. Lexical exclusions need disclosure and later semantic evaluation.
- **Regression / success metric:** memory revision/history unchanged after searches; next context-free search restores baseline; zero saved-hard-constraint relaxations. Implemented independently in this lab, not copied from Elip.

## OPP-EXP-03 — evidence and uncertainty contract

- **Type:** opportunity to validate/strengthen an already documented explanation feature. **Priority:** proposed P1.
- **Validation steps:** review five recommendations against visible job requirements and source resume; separately label missing salary/eligibility, closed jobs and repeated canonical postings. Do not label an unknown field as satisfied.
- **Expected:** supported fit claims, missing qualifications, explicit unknowns and known stale-job suppression. **Actual:** untested; no unsupported claim or duplicate confirmed.
- **Evidence:** public explanation promise [candidate questions](https://tryelip.ai/questions). Homepage carousel repetition is excluded from duplicate evidence.
- **User/business impact:** potentially less wasted review time; unsupported compensation or eligibility claims could damage trust.
- **Possible root cause if reproduced:** incomplete evidence normalization, deduplication or stale corpus metadata; all hypotheses.
- **Proposal:** field-level citations, tri-state constraint results, canonical posting identity and checked-at/closed metadata; replayable corpus/config snapshots for preview comparisons.
- **Trade-offs:** strict missing-evidence filtering reduces recall; verification bucket improves transparency without calling uncertainty a match.
- **Regression / success metric:** supported claims / adjudicated claims, unknown-evidence rate, known constraint violation rate and duplicate rate reported separately. Target zero unsupported factual assertions in fixed regression fixtures; do not claim population-level perfection.

## OPP-OUT-04 — consent-based learning from outcomes

- **Type:** opportunity; Elip's current policy unknown. **Priority:** proposed P2.
- **Validation steps:** in a disposable local fixture, record three candidate declines for frontend scope and a separate employer rejection. Inspect any suggested preference and its evidence. Confirm or dismiss it; compare rankings before/after.
- **Expected:** employer rejection does not imply dislike; a single decline does not create a permanent hard constraint. **Actual:** implemented/tested in this original lab; untested in Elip.
- **Evidence:** prototype event/feedback code and tests. Public documentation does not establish an Elip outcome-learning policy.
- **User/business impact:** potential improvement in match relevance with correction/suppression controls; no causal lift measured.
- **Root-cause claim:** none; this is a new workflow proposal.
- **Proposal:** event history, actor/reason distinctions, traceable soft suggestions, preview/confirmation and suppression.
- **Trade-offs:** sparse/selective feedback and selection bias; defer learned weights until enough consented data exists.
- **Regression / success metric:** zero automatic hard-memory promotions; every confirmed suggestion cites qualifying events; measure acceptance/dismissal plus constraint compliance.

## OPP-RES-05 — preserve resume facts through tailoring

- **Type:** evaluation opportunity; no Elip factual mutation observed. **Priority:** proposed P1.
- **Validation steps:** use an authorized disposable draft with explicit employers, dates, scope, numbers and qualifiers. Review tailored text without sending. Compare each claim, not only token overlap.
- **Expected:** original quantities, uncertainty, attribution and seniority remain true; unsupported additions require removal. **Actual:** untested in Elip.
- **Evidence:** Elip documents candidate review; [Tsenta's tailoring guide](https://help.tsenta.com/resume-tailoring-and-cover-letters) explicitly warns of possible stretched claims in its freer mode, accessed 2026-11-28. This is not evidence that Elip stretches claims.
- **User/business impact:** potential reduction in misleading applications and review burden.
- **Possible root cause if reproduced:** unconstrained generation or missing claim-level validation; unknown.
- **Proposal:** source-claim ledger, numeric/entity/qualifier checks, explicit diff and candidate approval. Preserve a source snapshot privately.
- **Trade-offs:** deterministic checks catch changed numbers but miss semantic inflation; human review remains necessary.
- **Regression / success metric:** exact preservation of protected facts in fixtures plus independently adjudicated unsupported-claim rate. A passed numeric check is not full factuality proof.
