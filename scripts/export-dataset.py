import json
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "services" / "api"))
from app.evaluations import EXTRACTION_CASES, QRELS  # noqa: E402
from app.seed import corpus  # noqa: E402

(root / "datasets" / "jobs.json").write_text(json.dumps(corpus(), indent=2), encoding="utf-8")
(root / "datasets" / "extraction.json").write_text(json.dumps([{"text": t, "expected_categories": sorted(c)} for t, c in EXTRACTION_CASES], indent=2), encoding="utf-8")
(root / "datasets" / "qrels.json").write_text(json.dumps(QRELS, indent=2), encoding="utf-8")
print("Exported deterministic corpus and evaluation fixtures.")
