# Synthetic fixtures

`services/api/app/seed.py` is the authoritative deterministic generator of 240 fabricated jobs. Date anchor: 2026-11-28. It covers ten role families, four cities, remote/onsite/hybrid/unknown work modes, company stages, employment types, missing salary/authorization and expired listings. IDs begin `syn-`; source references are dataset IDs, never real employer URLs.

`scripts/export-dataset.py` exports the corpus and evaluation fixtures here. The 13 graded relevance judgments are engineer-authored synthetic labels for one fixed query, not independent human assessment. See EVALUATION.md.
