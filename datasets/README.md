# Synthetic fixtures

`services/api/app/seed.py` generates 840 fabricated jobs. The original `corpus()` and `jobs.json` preserve 240 jobs across ten role families; `expanded_corpus()` adds 600 jobs across 30 additional families, with stable `syn-v3-000` through `syn-v3-599` IDs. Date anchor: 2026-11-28. The full pool covers 40 role titles, 35 named locations, remote/onsite/hybrid/unknown modes, stages, missing salary/authorization and expired listings. Seeding adds missing rows without rewriting existing jobs or application IDs. Sources are dataset IDs, never real employer URLs.

`scripts/export-dataset.py` exports the corpus and evaluation fixtures here. The 13 graded relevance judgments are engineer-authored synthetic labels for one fixed query, not independent human assessment. See EVALUATION.md.

The original MIT vocabulary is `services/api/app/data/career-vocabulary.json`: 467 concepts, including 343 technology/skill concepts and 40 role families. The runtime reads the same packaged JSON in Python and Pyodide. Append new role families deliberately: reordering the frozen v3 generator would change its family-to-ID assignment. Version new corpus generations rather than reusing IDs for different jobs.

`app/memory_evaluations.py` contains separate v3 extraction, recall and four expanded-relevance fixtures. They are engineer-authored regression scenarios, not independent human labels. `python scripts/evaluate-memory.py --scale` recreates them, plus 1,000 items and 5,000 synthetic messages, in an isolated database/savepoint. It never changes the reviewer's career memory.
