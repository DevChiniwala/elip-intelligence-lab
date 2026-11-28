"""Run from repo root after setup. Writes the actual, timestamped evaluation artifact."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "services" / "api"))
from app.db import SessionLocal  # noqa: E402
from app.evaluations import run  # noqa: E402
from app.seed import seed  # noqa: E402

if __name__ == "__main__":
    with SessionLocal.begin() as session:
        seed(session)
        result = run(session, "demo")
    destination = ROOT / "evals" / "latest.json"
    destination.parent.mkdir(exist_ok=True)
    destination.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result, indent=2))
