# Implementation and investigation roadmap

This roadmap extends an existing original implementation. Priorities are proposed and depend on evidence; they are not claims about Elip's internal roadmap.

| Workstream | Status | Acceptance evidence |
|---|---|---|
| Permitted scope / REA readiness | Completed | Written scope; pinned REA 6.10.1 and supported Node; actual scoped local MCP calls; no global MCP registration changed. |
| Public architecture / competitive sources | Completed within public scope | Timestamped public browser metadata and linked official product docs. Server architecture explicitly unknown. |
| Authenticated baseline | Blocked | User reports login, but browser tool rejects permission; isolated browser returns 403. Need one approved normal UI session, not cookie transfer or a bypass. |
| Nine one-variable recommendation trials | Prepared, not executed | Machine-readable experiments with relevance/constraint/uncertainty labels and restoration rules. |
| Persistence, old preference, freshness, duplicates and tailoring trials | Prepared, not executed | Repeated session/claim observations; no applications sent. |
| Temporal memory / preview / outcome feedback | Existing original implementation | Persistent versions, CAS transactions, snapshot isolation, event history and confirmed feedback tests. |
| Temporary search / explicit negative intent | Implemented independently | Request-scoped UI/API context, hard-constraint intersection, bounded soft penalties, audit snapshots, regression checks. |
| Metric and resume-fact fixtures | Executed locally | Actual generated JSON; unknown measurements remain null and deliberately faulty synthetic examples are detected. |
| Browser, CI and public publication | Completed for the independent prototype | Both database suites, six browser tests, Docker smoke, Pages build/deploy and public-URL workflow passed; see [receipt](docs/research-verification.json). |

## 1. Unblock useful account observations

Use a normal approved browser connection in the authorized account. Record only a sanitized current-preference baseline and visible functional surfaces. Confirm that the selected profile is safe for reversible preference tests. Do not invent a new candidate resume in a public employer-visible account. Read settings before changing them, preserve the baseline privately and restore through normal controls.

Start with remote-only versus remote-or-Bengaluru, then one negative preference. Repeat only if an apparent failure warrants confirmation. This provides more decision value than extracting additional static code. If the browser remains inaccessible, retain unexecuted trials and the explicit coverage limitation.

## 2. Validate priority opportunities

For OPP-CTX-02, test temporary-vs-lasting scope before expanding the memory inspector. For OPP-EXP-03, adjudicate missing salary/eligibility and explanation claims rather than relying on a compatibility number. For OPP-RES-05, independently compare numbers, dates, seniority, qualifiers and attribution in a reviewed draft. Do not send it. Promote an opportunity to an issue only after reproducing actual vs expected behavior with cited evidence.

## 3. Integrate the smallest proven improvements

The lab's memory service can sit behind a host platform's own authentication and profile adapter. Pass temporary context separately from durable memory writes. Use the existing shared ranking/preview engine rather than separate comparison heuristics. Preserve original context on application records. Continue treating feedback as a consent workflow, not a trained reinforcement-learning system.

Add a provenance inspector or confirmation prompt only where research shows users need it. Keep positive/negative and hard/soft semantics explicit; adding a negative weight without defining missing-evidence and contradiction behavior is insufficient.

## 4. Measure before scaling

Expand beyond one synthetic profile and one engineer's labels before tuning weights. Use licensed corpus snapshots, multiple intents and independent judgments. Track correction rate, hard-constraint breaches, unknown-evidence coverage, explanation support, suggestion acceptance/dismissal and task completion. Downstream interview/offer conversion is observational and heavily confounded; do not claim causation from this prototype.

Defer semantic cross-encoders, queues and learned feedback weights until relevance and latency measurements justify them. Resume generation requires claim-level review beyond the structured fixture. Production identity, retention/deletion, hosting controls and audit access must be supplied by the integrating platform.
