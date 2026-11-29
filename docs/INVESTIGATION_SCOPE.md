# Elip product investigation: permitted scope

Established 2026-11-28 from the user's instruction, before browser interaction. This is product engineering research, not security testing.

## Authority and boundaries

- Public resources: `tryelip.ai`, its documented dashboard/app entry, `tsenta.com`, `help.tsenta.com`, and the public `morluto/rea` repository/docs.
- Account interaction: only the user's authorized Elip account, through visible normal UI, after a usable signed-in session is available. An authenticated Tsenta session has not been provided.
- Permitted operations: reading public documentation, observing UI/DOM/accessibility and bounded performance metadata, normal job searches, reversible preference experiments with baseline/restoration, and sanitized screenshots.
- Excluded: authentication or bot-protection bypass, challenges solved automatically, stealth flags/proxy rotation, other tenants, guessed endpoints, replayed private requests, source-map recovery/decompilation, secrets/cookies/storage inspection, request/response body captures, packet capture, employer application submissions, recruiter messages, introductions, purchases and destructive account actions.
- Resume testing: compare a reviewed draft with its source; never submit it. Use synthetic facts only in local fixtures unless a separate disposable product account is explicitly supplied. Do not replace a real account's resume with fabricated claims.
- Limit experiments to one ordinary UI request at a time. Stop on rate limits, access controls or service errors. No load tests.

## Tool policy

REA's browser CDP observation tools are relevant. Binary/debugger/Frida/interception features are unnecessary. Install from the official npm distribution on D:, omit optional native providers, use a supported Node version, and run a local stdio MCP connection restricted to browser discovery. No unauthenticated HTTP MCP listener or global agent configuration change is needed. Review the actual advertised schemas before each kind of call.

Playwright/Chrome DevTools may inspect normal page structure and aggregate timing. They may not interrogate private application stores, cookies or hidden backend implementation. Do not treat tool-generated inferences as observations of Elip's backend.

## Evidence and publication

Raw authenticated evidence stays outside Git under `D:\OpenSource\reviews\elip-investigation-private`. Browser profile storage stays outside the repository. Only an explicit allowlist of sanitized observations, cropped screenshots without identifiers and engineer-authored synthetic fixtures can be committed. Do not publish HARs, browser profiles, session exports, tokens, contact details, resume content or unrelated tabs. Source URLs have no query strings or account identifiers.

Every claim must be labelled **documented**, **observed**, **inference**, **opportunity**, or **unknown**. Documentation is a vendor claim, not proof of runtime quality. A blocked experiment has null metrics, never zero violations or perfect precision. A local prototype result is not an Elip result.

## Sequence and gate

1. Inventory REA capabilities; record tool/version/readiness evidence.
2. Review public resources and establish a signed-in UI baseline if accessible.
3. Run one-variable experiments with unchanged profile, retrieval cohort and fresh conversations wherever the UI permits; record confounders.
4. Review/label evidence, issue register and evaluation denominators.
5. Extend the original independent prototype only for documented product opportunities or validated observations. Do not frame its features as fixes for unobserved Elip defects.
6. Execute local regression checks and publish sanitized reports only after reviewing the staged files.

Initial Nov 28 access result: both entry paths returned Cloudflare HTTP 403 in an isolated browser and native permission initially failed. On Nov 29 local time, user-approved native Chrome access succeeded and a baseline was observed. The user left the window idle for normal reversible tests. REA/CDP remained public-only; no debugging port was enabled on the signed-in browser, no cookies transferred and no access boundary bypassed. Original visible settings were restored and reloaded; tracker/resume records were read only. [Authenticated supplement](evidence/elip-2026-11-29/README.md).


## Approved deep-audit supplement

The user approved the 54-case plan, chose the existing account and explicitly selected one clearly labelled manual tracker test opportunity. Normal stage/date/correction/reopening tests were allowed on that record only, with cleanup through supported UI. Existing applications and resume facts were preserved; no resume changes, employer applications or messages were approved/sent. The test record remains in collapsed Closed because a separate archive control was not established; no permanent deletion was attempted.

Product observations used Playwright in dedicated visible Chrome with normal user sign-in. No cookies were copied or read. Native Computer Use only closed the orphaned owned audit window after a tool reset; the same profile was reopened under Playwright. The other Chrome window was untouched. PDF downloads were retried with downloads enabled; native failure was observed without a security exception. Raw resume previews/text remain private. [Latest evidence](evidence/elip-deep-memory-2026-11-29/README.md).
