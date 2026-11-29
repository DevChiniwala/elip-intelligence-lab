# Implementation and investigation roadmap

Updated **2026-11-29**, following the executed memory-focused audit. [Ledger](datasets/research/deep_memory_audit.json) · [Issue register](ISSUE_REGISTER.md).

## 1. Preserve demonstrated strengths

Keep explicit saved settings, request-only scope, confirmation separation and per-change resume review. Current versus superseded intent and expiry recaps worked in bounded tests. Preserve these behaviors in regression fixtures before changing orchestration. Do not infer a need to replace Elip's unknown ranking or memory implementation.

## 2. Address evidence-backed failures

- **CITY-01:** retain dormant city selections when a work mode makes them inactive, or clearly explain/confirm reset. Acceptance: two saved round trips preserve the previous set, while inactive cities do not broaden active hard constraints.
- **LOC-02:** reconcile job header/structured metadata with conversational filtering. Acceptance: the known in-office listing is included in a city-only fixture; source references and unknowns remain distinct; missing-field rate and false negatives measured separately from unsafe inclusions.
- **CLAIM-03:** preserve measurement scope and qualifiers, not only numbers. Acceptance: a retrieval benchmark cannot become a whole-pipeline claim without source evidence and explicit review. The original structured synthetic regression executes this invariant; prose extraction needs separate evaluation.
- **EXPORT-04:** reproduce the native download errors in an ordinary supported browser and inspect developer-owned delivery diagnostics. Acceptance: a complete readable file saves after preview readiness, with useful errors on failure. Do not bypass security controls or assume the cause from this audit.

The earlier card-count issue remains a historical incident with successful later counterexamples. Keep card IDs, final endorsed IDs and limits consistent; estimate prevalence only through controlled repeated scenarios.

## 3. Integrate the original proof of concept narrowly

The lab already implements temporal versions, provenance, revision-checked commits, shared ranking previews, event-based application tracking and confirmed feedback. Integrate either vertical behind a platform's own identity/corpus adapters. Add source-field normalization and supplied claim-scope checks through these boundaries. The live Pages runtime remains a synthetic, private-to-device review edition rather than a production multi-user backend.

Prefer progressive preference provenance and a before/after match preview over adding more onboarding questions. Keep request context separate from lasting writes and retain original recommendation context on applications. Clarify actor/reason before turning an ambiguous outcome into lasting memory. Do not add mass applications or sending authority.

## 4. Close the remaining evidence gaps

The 54-case assessment has 39 passes, four failures, ten inconclusive cases and one unsupported case. Finish canonical requisition resolution, independent relevance/eligibility labels, fresh general-thread isolation, cross-device retention, a new controlled resume-generation pair, full notes/reminder/archive coverage and an ordinary-browser download comparison. No destructive privacy deletion or other-user access belongs in this account audit.

Expand to consented profiles and independently reviewed corpus snapshots before tuning learned weights. Track field retention, false unknowns, constraint compliance, candidate corrections, claim support, preview comprehension and outcome-suggestion acceptance. Interview/offer changes remain observational and confounded. Add model complexity, queues or cross-encoders only after relevance/latency measurements justify them.


## Follow-up introduction extension

Add the user-reported INTRO-05 supplement without changing prior firsthand results. Implement independent request/meeting/event/outbox state, outcome confirmation after the first interview, idempotent retry reconciliation, demo delivery and hiring-team responses. Verify both database profiles, transaction rollback, privacy, time conversion, mobile accessibility and the device-local Pages workflow. Publish actual execution receipts; real employer messaging/calendar integrations remain future adapter work.
