"""Export the documented public API schema without running requests or startup."""

import json
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "services/api"))

from app.main import app

output = root / "docs/openapi.json"
output.write_text(json.dumps(app.openapi(), indent=2) + "\n", encoding="utf-8")
print(f"Exported {len(app.openapi()['paths'])} OpenAPI paths to docs/openapi.json")
