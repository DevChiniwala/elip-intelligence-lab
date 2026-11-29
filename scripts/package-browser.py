"""Package only public Python source, migrations and the browser ASGI adapter."""

import zipfile
from pathlib import Path

root = Path(__file__).resolve().parents[1]
api = root / "services/api"
target = root / "apps/web/public/browser-app.zip"
target.parent.mkdir(parents=True, exist_ok=True)
with zipfile.ZipFile(target, "w", compression=zipfile.ZIP_DEFLATED) as archive:
    for folder in ["app", "migrations"]:
        for source in sorted((api / folder).rglob("*")):
            if source.is_file() and source.suffix in {".py", ".json"}:
                archive.write(source, source.relative_to(api))
    for name in ["browser_runtime.py", "alembic.ini"]:
        archive.write(api / name, name)
print(
    f"Packaged browser engine: {target.stat().st_size} bytes; no database, environment file or credentials."
)
