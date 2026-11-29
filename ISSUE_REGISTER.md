# Issue register

Updated **2026-11-29**, after the authorized deep audit. [Ledger](datasets/research/deep_memory_audit.json) · [Evidence](docs/evidence/elip-deep-memory-2026-11-29/README.md). Findings distinguish observed behavior, source support and unknown root causes. No private backend algorithm is claimed.

## CITY-01 — saved work-mode round trip resets dependent city selections

- **Classification / priority:** reproduced UI behavior from a verified saved baseline; proposed P2. Supersedes the earlier inconclusive SUS-CITY-02 investigation.
- **Reproduction:** establish/reload a saved baseline with two city tags and all modes; deselect hybrid/on-site, Save, reload, then re-enable those modes. Inspect before saving restoration. Repeat after restoring and reloading the baseline.
- **Expected:** retain inactive city selections for reactivation, or explain/confirm their reset.
- **Actual:** zero city tags after both saved round trips. An unsaved off/on cycle retained both; Discard restored an audit-created edit correctly.
- **Evidence:** [before](docs/evidence/elip-deep-memory-2026-11-29/city-baseline-redacted.png), [after](docs/evidence/elip-deep-memory-2026-11-29/cities-after-saved-roundtrip.png), M13/M14/M16. Original values were re-entered, saved, reloaded and field-compared successfully.
- **User impact:** re-entry work and unexpected preference loss when exploring work modes. **Business impact:** potential trust/correction burden; unmeasured.
- **Possible root cause:** client reset, serialization or rehydration policy; all hypotheses. Intentional reset is also possible but was not explained in the observed flow.
- **Proposal:** distinguish inactive dependent values from deleted values; retain provenance and confirm any irreversible reset.
- **Trade-offs:** retained inactive preferences need clear active-state semantics and must not silently broaden matching constraints.
- **Regression / success:** A→remote-only→A keeps the original city set across save/reload; unsaved/discard controls stay correct; zero unexplained dependent-field differences in repeated fixtures.

## LOC-02 — available job-city evidence becomes unknown during chat filtering

- **Classification / priority:** reproduced source-supported false-negative example; proposed P1.
- **Reproduction:** assess the same existing three-role cohort for an explicitly stated Bengaluru/Bangalore office only; remove earlier request-only filters; compare the answer with Swift's displayed detail and source. Repeat the city-only question, then request its field evidence.
- **Expected:** use the stated city with its source, rather than exclude a known city match as unknown.
- **Actual:** two comparisons excluded Swift and another fact probe called the city unknown. The Elip header already states Bengaluru; the [primary listing](https://wellfound.com/jobs/3020063-frontend-developer-intern), accessed Nov 29, states Bangalore Urban with in-office work.
- **Evidence:** [header](docs/evidence/elip-deep-memory-2026-11-29/swift-job-location.png), [answer](docs/evidence/elip-deep-memory-2026-11-29/city-filter-false-unknown.png), M04/M04B/F04/F06.
- **User impact:** an eligible city match is lost despite available evidence. **Business impact:** potentially lower useful recall and trust; population effect unmeasured.
- **Possible root cause:** incomplete normalization, omitted metadata in tool/model context, stale cached evidence or source precedence. None is established.
- **Proposal:** merge structured header and description evidence with field-level provenance; expose contradictions; audit false unknowns alongside unsafe inclusions.
- **Trade-offs:** source disagreement and stale values require checked-at metadata and a tri-state result, not blind acceptance of either source.
- **Regression / success:** a city-only fixture includes the known in-office match; missing city stays unknown; no known header field is silently dropped. Report source-field retention and false negatives separately from hard-inclusion violations.

## CLAIM-03 — an unapproved rewrite broadens a measurement's scope

- **Classification / priority:** observed source-support gap in a proposed edit; actual claim falsity unknown. Proposed P1 quality guard.
- **Reproduction:** inspect the existing tailoring task's second proposed text edit against its “Yours” statement; compare metric scope as well as numeric tokens. Do not Apply or send.
- **Expected:** a subcomponent latency statement keeps its scope unless broader evidence exists.
- **Actual:** a retrieval-latency claim becomes a pipeline-latency claim with its number retained. Three text-edit pairs retained numeric tokens; numeric preservation alone missed this change.
- **Evidence:** private before/after records are hashed in the ledger; candidate resume content is not public. The original [synthetic regression](datasets/research/claim_scope_regression.json) reproduces the general failure pattern without candidate facts. Four proposals remained unreviewed.
- **User impact:** a plausible rewrite may overstate what was measured. **Business impact:** review burden and possible trust risk if accepted; no misleading application was sent in this audit.
- **Possible root cause:** optimizing job-language alignment without preserving measurement qualifiers; hypothesis only.
- **Proposal:** source-claim ledger including subject, metric, scope, conditions, value/unit and qualifier; highlight changed scope for review.
- **Trade-offs:** deterministic checks need correct structured annotations; semantic extraction can itself err. Retain candidate judgment and the observed per-change controls.
- **Regression / success:** identical numbers with a changed metric/qualifier are flagged; unchanged faithful claims pass. Evaluate extraction and human claim support separately before claiming general factuality.

## EXPORT-04 — PDF download fails in the controlled Chrome session

- **Classification / priority:** repeatable session-level browser failure; product causality and wider prevalence inconclusive. Proposed P1 investigation.
- **Reproduction:** open a fully rendered original PDF preview and Save PDF; separately use Download PDF in the tailoring review; retry in the same dedicated supported Chrome profile with downloads explicitly enabled; inspect normal browser Downloads status.
- **Expected:** a complete readable file downloads, or an actionable error appears.
- **Actual:** three downloads report “Failed - Download error”; another attempt produced no download event. Previews and text layers remained readable.
- **Evidence:** [native status](docs/evidence/elip-deep-memory-2026-11-29/browser-download-error.png); filenames, source URLs and resume content excluded. No security exception was clicked.
- **User / business impact:** file export unavailable in this environment; candidate completion and support impact unmeasured outside this session.
- **Possible root cause:** client download lifecycle, delivery/auth, browser policy or automation environment. No authenticated headers/bodies were inspected; no cause established.
- **Proposal:** reproduce in an ordinary supported browser and use developer-owned delivery diagnostics; keep the download button readiness/error state explicit.
- **Trade-offs:** signed links, file lifetime and browser compatibility must preserve access controls; do not weaken security to make a test pass.
- **Regression / success:** valid export saves nonempty readable content matching reviewed state; expired/unready delivery yields useful errors; test supported ordinary and automated browsers independently.

## UI-COUNT-01 — historical card/shortlist inconsistency, successful later controls

- **Classification / priority:** one observed nine-card batch under a five-result request; proposed P2. Prevalence unknown.
- **Reproduction / expected:** request up to five verified matches; compare visible cards and final endorsed IDs. Expected count/ID consistency.
- **Actual:** original batch nine, final shortlist four, with assistant acknowledgement. Later follow-ups returned one, zero and four cards under the cap; the latest four had four corresponding summaries. These differing prompts/pools are not a controlled prevalence estimate.
- **Evidence:** [original request/correction](docs/evidence/elip-2026-11-29/README.md), latest F01A/F01B.
- **Impact / hypothesis:** extra review and unclear endorsement; early rendering or inconsistent caps are possible, not diagnosed internals.
- **Proposal / trade-off:** shared eligible/verification/excluded contract and consistent IDs/limit; balance early exploratory output against time to validated results.
- **Regression / success:** a nine-candidate/four-eligible fixture under cap five displays the four endorsed IDs consistently; zero unexplained card/text mismatch in repeated reviewed scenarios.

## Access and interpretation notes

The earlier isolated-browser 403 remains historical. Normal user sign-in in a dedicated visible Chrome profile enabled Playwright testing. A tool reset required reopening that owned profile, not an auth bypass. Similar Fam/Fampay titles with different source URLs remain unconfirmed canonical duplicates. Historical opportunity notes below remain proposals; the latest observations supersede any older “untested” statements where the new ledger explicitly records coverage.

## OPP-MEM-01 — inspectable temporal memory and consequential-change previews

- **Classification / priority:** original product opportunity, P1 research; current full availability unknown.
- **Validation / expected:** inspect source, active value, history, valid time and a remote-to-relocation change; confirm consequences before committing; retain unrelated preferences.
- **Actual / evidence:** saved work-mode changes survived reload and a pending role draft remained separate. History, rollback and match-impact previews were not established. Elip already documents persistent preferences. [Questions](https://tryelip.ai/questions), accessed Nov 28; OBS-SAVE-01/OBS-DRAFT-01.
- **User / business impact:** potentially fewer repeated corrections and greater trust; unmeasured.
- **Root cause claim:** none. Stale-memory mechanisms are hypotheses only if a failure is later reproduced.
- **Proposal / trade-offs:** bitemporal structured versions, provenance, revision checks and isolated same-corpus previews; balance history retention against privacy deletion and query complexity.
- **Regression / success:** historical A and current B reconstruct correctly; restore appends C; previews do not mutate; expired/deleted constraints have no effect. Implemented and tested independently in this lab.

## OPP-CTX-02 — transparent lasting, temporary, hard and soft scope

- **Classification / priority:** strengthen an observed successful behavior, P1; not observed temporary-memory leakage.
- **Validation / expected:** fixed-cohort temporary filter, inspect saved settings, compare soft avoidance with hard exclusion, then fresh-thread baseline.
- **Actual / evidence:** two remote jobs retained from three; visible saved modes unchanged. Explicit soft avoidance kept the only pay-qualified fallback; hard ban returned none. Fresh-thread hidden memory not tested. OBS-TEMP-01/OBS-NEG-01.
- **Impact / possible root cause:** clearer user control could reduce mistaken corrections; no diagnosed backend cause or measured lift.
- **Proposal / trade-offs:** display scope/strength, request-scoped context and explicit conflict previews. More controls can burden onboarding; progressive disclosure helps. Lexical negatives require disclosure.
- **Regression / success:** saved revision unchanged after temporary searches, zero silent hard-constraint relaxation; measure user scope comprehension separately from ranking quality. Original lab implementation already covers these contracts.

## OPP-EXP-03 — field evidence, uncertainty and freshness

- **Classification / priority:** validate and strengthen existing explanations, P1.
- **Validation / expected:** adjudicate actual profile/job claims, salary currency/period/lower bound, canonical requisitions and expiry; unknown must remain unknown.
- **Actual / evidence:** strict salary follow-up handled unknown currency and lower ranges explicitly; one survivor corroborated. Remaining sources, duplicate identity and freshness unadjudicated. A “Live job (estimated)” label alone is not employer verification. OBS-PAY-01, [public source](https://unstop.com/o/1803889), accessed Nov 29.
- **Impact / possible root cause:** potential reduction in wasted review and unsupported assertions; incomplete normalization or stale metadata are hypotheses, not findings.
- **Proposal / trade-offs:** tri-state decisions, field-level evidence, canonical apply identity and checked-at metadata. Strict unknown filtering reduces recall; a clearly separate verification bucket preserves options.
- **Regression / success:** unknown currency fails a currency-specific minimum; use salary lower bound; report supported/unsupported/unknown claims separately and measure canonical duplicate rate only with sufficient identity evidence.

## OPP-OUT-04 — consent-based learning from outcomes

- **Classification / priority:** original opportunity, P2; observed tracker does not establish Elip's learning policy.
- **Validation / expected:** disposable local fixture with three candidate declines and a separate employer rejection; inspect, preview, confirm or suppress the suggestion.
- **Actual / evidence:** tracker was read only. Original lab event/feedback workflows and regression tests execute this scenario; no Elip decline experiment or applications submitted.
- **Impact / root cause:** potential relevance and trust benefit, unmeasured; no vendor root-cause claim.
- **Proposal / trade-offs:** actor/reason distinctions, atomic history and evidence-backed soft suggestions requiring confirmation; account for sparse feedback and selection bias before learned weights.
- **Regression / success:** no employer rejection counted as dislike; no automatic hard-memory promotion; every confirmed suggestion cites qualifying events; measure acceptance and correction rates with constraint compliance.

## OPP-RES-05 — resume claim preservation

- **Classification / priority:** evaluation opportunity, P1; no factual mutation established.
- **Validation / expected:** compare a controlled original/draft pair for employers, dates, attribution, numbers and qualifiers; never send.
- **Actual / evidence:** three existing versioned previews and four pending proposals were compared. A proposed metric-scope broadening is recorded in CLAIM-03; fresh controlled generation remains unexecuted. OBS-RES-01. Elip documents candidate review; Tsenta documents review/diff and warns about freer rewriting. [Elip](https://tryelip.ai/questions), [Tsenta](https://help.tsenta.com/resume-tailoring-and-cover-letters), accessed Nov 28.
- **Impact / possible root cause:** unsupported claims could burden users and mislead employers; unconstrained generation is a hypothesis, not an Elip diagnosis.
- **Proposal / trade-offs:** source-claim ledger, numeric/entity/qualifier checks, reviewable diff and explicit approval. Numeric equality alone misses semantic inflation.
- **Regression / success:** protected facts preserved in supplied fixtures and independently adjudicated unsupported-claim rate measured. The lab's structured synthetic checks do not constitute a live resume-tailoring benchmark.


## INTRO-05 — Follow-up introduction request fails (user report)

- **Classification / priority:** user-reported, not independently reproduced; proposed P1 high. Separate from the frozen 54-case firsthand audit.
- **Reported reproduction:** use an opportunity with an earlier interview whose scheduled time has passed; request a follow-up meeting; confirm/save; repeat. The user reports three consecutive saving errors.
- **Expected:** save a new follow-up request or provide an actionable reason and recovery path. Preserve the earlier meeting. Check for an existing request before retrying.
- **Reported actual:** repeated generic saving error prevents progress through this workflow. Whether a request was persisted despite the UI error is unknown. The meeting's actual outcome, exact occurrence time and verbatim error were not supplied.
- **Evidence:** [sanitized user-report record](datasets/research/followup_introduction_report.json). No screenshot or firsthand reproduction is claimed; this report does not add three assessed cases or alter audit failure rates.
- **User impact:** the reported candidate cannot arrange the next meeting through the affected flow. **Business impact:** potential interruption of candidate–employer connections and support burden; prevalence and revenue effect unmeasured.
- **Possible root causes:** invalid completed/expired-state transition; a lifetime candidate–role uniqueness rule; stale action targeting the old introduction; generic client error translation; missing distinction between initial and follow-up requests. All are hypotheses, not observed backend defects.
- **Proposal:** separate meeting and request records, explicit outcomes and transitions, one pending request rather than lifetime uniqueness, idempotent commands and a transactional notification outbox. Reconcile uncertain saves before retrying. Notify only after successful persistence and delivery processing.
- **Trade-offs:** extra states and reconciliation add engineering/UI complexity. Elapsed time does not prove completion; require outcome confirmation. The independent lab uses a synthetic hiring-team inbox and has no real email/calendar delivery guarantee.
- **Regression / success:** after exactly one completed interview, save a distinct follow-up; three retries produce one request; delivery retry preserves its ID; acceptance creates one new meeting; previous records survive; every failed operation shows an actionable state. Measure these as synthetic prototype invariants, not Elip pass rates.
