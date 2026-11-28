# Implementation plan

Recorded 2026-11-28 before implementation. Independent research prototype; all demo identities and jobs are synthetic.

1. Foundation: modular FastAPI monolith, SQLAlchemy relational storage, Alembic migration, deterministic corpus of 240 jobs, Next.js shell. Verify seed and migrations.
2. Memory: validated extraction, provenance, bitemporal versions, optimistic concurrency and transactional revision checks. Verify ambiguity, expiry, reconstruction, deletion and persistence.
3. Matching: immutable corpus/configuration snapshots, deterministic hard filters, hybrid retrieval, RRF and explainable reranking. Preview and explicitly commit or cancel. Verify isolation and stale protection.
4. Applications: atomic current-state/event updates, idempotent transitions, corrections, notes and original recommendation snapshots. Verify state machine and tenant ownership.
5. Feedback: distinguish employer outcomes, require repeated candidate signals, propose soft preference, reuse preview and require explicit confirmation.
6. Evaluation: execute labelled synthetic fixtures, compare three pipelines, persist actual results. Business tests include provider failure and injection resistance.
7. Interface: seven routes, responsive warm minimal design, keyboard-accessible board and drawers, real API integration, optimistic rollback and errors. Verify with Playwright.
8. Delivery: screenshots, README/design/security/evaluation/competitive analysis, CI, Docker and deployment instructions. Report executed checks and remaining limits honestly.

Public resources reviewed: tryelip.ai, /agents, /questions; tsenta.com, /mcp, /pricing; help.tsenta.com and /turn-on-auto-apply; linear.app; attio.com. No signed-in product testing. See COMPETITIVE_ANALYSIS.md for scoped observations.
