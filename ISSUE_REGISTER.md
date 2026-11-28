# Issue register

Updated **2026-11-29**. One presentation inconsistency was observed in a traced live search. General personalization defects, duplicate listings and resume fabrication are not established. Priorities are proposed engineering triage, not Elip commitments. [Evidence](docs/evidence/elip-2026-11-29/README.md).

## UI-COUNT-01 — displayed cards exceed the request and differ from the final shortlist

- **Classification / priority:** confirmed single-session observation; a modified-prompt follow-up respected the cap; independent exact reproduction and prevalence unknown. Proposed **P2**.
- **Preconditions:** authorized account, existing master chat with paid-internship context, saved remote-only work mode. Pending role draft left unconfirmed.
- **Reproduction recipe:** save remote-only normally; reload to verify; request up to five verified remote frontend opportunities, preserve other settings and explicitly forbid broadening or applying; record the new card batch and completed assistant answer. Restore the original settings. This recipe produced one incident. A more explicit temporary-scope follow-up returned one card and one final named role, so the count mismatch did not recur; it is not an exact frozen-corpus repeat. The offline replay is not a live reproduction.
- **Expected:** at most five endorsed recommendations; exploratory candidates clearly separated from the final verified set.
- **Actual:** nine visible cards, followed by an assistant acknowledgement of the excess and a four-job shortlist. Nine of nine cards were labelled remote: this is not a demonstrated remote-constraint failure.
- **Evidence:** [request](docs/evidence/elip-2026-11-29/requested-limit.png), [nine-card caption](docs/evidence/elip-2026-11-29/nine-card-count.png), [correction](docs/evidence/elip-2026-11-29/shortlist-correction.png), OBS-SEARCH-01 in the [dataset](datasets/research/account_observations.json).
- **User impact:** extra review work and uncertainty about which cards the assistant endorses. No measured task-time or hiring effect.
- **Business impact:** potential trust loss in selective matching; revenue/retention impact unmeasured.
- **Possible root cause:** early candidate rendering before final verification or inconsistent output caps are hypotheses. The private retrieval/tool/UI implementation is unknown.
- **Proposed solution:** a shared typed result contract for eligible, needs-verification and excluded candidates; apply the requested limit to the endorsed collection; render the final answer from those same IDs. If exploratory results are streamed, label and reconcile them explicitly.
- **Trade-offs:** waiting for validation increases time to first endorsed result; separate exploratory cards preserve responsiveness but add UI complexity.
- **Regression:** feed a nine-candidate fixture with four verified eligible IDs and a limit of five; the endorsed cards and final text must contain exactly those four IDs, never all nine. Also test insufficient results, unknown pay and delayed verification. Offline evidence replay currently detects the observed count mismatch, not an Elip fix.
- **Success metric:** zero card/text/limit inconsistencies across a repeated, independently reviewed scenario set; report sample size and time to first validated result.

## SUS-CITY-02 — dependent city selection after a saved work-mode round trip

- **Classification / priority:** suspected behavior, **not a confirmed data-loss defect**. Proposed P2 investigation.
- **Recipe:** establish and reload a saved city baseline; save remote-only with city-dependent controls hidden; reload; re-enable city-dependent modes; inspect tags without saving a destructive change; restore the original state.
- **Expected:** retained dependent values or an explicit reset explanation. **Actual:** tags were absent after the first saved round trip, but their initial saved persistence had not been independently verified. A later verified **unsaved** toggle control retained both tags.
- **Evidence:** OBS-CITY-01 and private restoration receipt, with source hashes in the [sanitized dataset](datasets/research/account_observations.json). No private city values published. Original visible values were re-entered, saved and verified by reload; diagnostic draft discarded.
- **User / business impact:** possible re-entry burden and loss of confidence if durable loss is reproduced; no established loss rate.
- **Possible root cause:** dependent-field reset policy or an initially unsaved baseline; neither established.
- **Proposal / trade-off:** first repeat with a verified saved baseline; if reset is intentional, disclose it or retain dormant selections. Retention avoids re-entry but needs clear inactive-state semantics.
- **Regression / success metric:** saved A → remote-only → saved A preserves the exact city set, or presents explicit reset consent; zero unexplained differences in the controlled repeated fixture.

## ACCESS-01 — historical investigation access restriction, native access resolved

- **Classification / priority:** investigation limitation, not an Elip outage. Resolved for native UI on Nov 29; isolated-browser access remains separate.
- **Recipe / expected / actual:** normal isolated chat/dashboard navigation received 403; native tools initially rejected browser permission. After user approval, authorized native Chrome access succeeded.
- **Evidence:** [historical receipt](docs/evidence/elip-2026-11-28/access-observations.json), [resolution](docs/evidence/elip-2026-11-29/account-observations.json).
- **Impact / root cause:** earlier coverage was blocked; tool permissions and Cloudflare response do not diagnose application authentication or ranking.
- **Resolution / trade-off:** use the approved normal UI; do not transfer cookies, enable debugging on the account browser or bypass protection. Native observation has less precise timing and DOM instrumentation.
- **Regression / success:** a permitted account baseline was actually recorded with no scope expansion. No product fix proposed.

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
- **Actual / evidence:** version and preview surfaces observed, but artifact provenance did not establish a controlled pair. Fact audit remains unexecuted. OBS-RES-01. Elip documents candidate review; Tsenta documents review/diff and warns about freer rewriting. [Elip](https://tryelip.ai/questions), [Tsenta](https://help.tsenta.com/resume-tailoring-and-cover-letters), accessed Nov 28.
- **Impact / possible root cause:** unsupported claims could burden users and mislead employers; unconstrained generation is a hypothesis, not an Elip diagnosis.
- **Proposal / trade-offs:** source-claim ledger, numeric/entity/qualifier checks, reviewable diff and explicit approval. Numeric equality alone misses semantic inflation.
- **Regression / success:** protected facts preserved in supplied fixtures and independently adjudicated unsupported-claim rate measured. The lab's structured synthetic checks do not constitute a live resume-tailoring benchmark.
