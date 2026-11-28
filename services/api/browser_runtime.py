"""Single-worker ASGI adapter for the GitHub Pages demo; domain services remain unchanged."""

import asyncio
import json
import os
import sys
from contextlib import asynccontextmanager
from pathlib import Path
from urllib.parse import urlsplit

os.environ.update(
    DATABASE_URL="sqlite:////elip-intelligence-lab-data/elip.db",
    DEMO_MODE="true",
    LLM_PROVIDER="demo",
    OPENAI_API_KEY="",
    RATE_LIMIT_PER_MINUTE="10000",
)
os.chdir("/app")
sys.path.insert(0, "/app")


# Emscripten has one Python execution thread. Preserve FastAPI validation/dependency
# cleanup while executing synchronous callables inline in this serialized worker.
async def inline(function, *args, **kwargs):
    return function(*args, **kwargs)


@asynccontextmanager
async def inline_context(context, **_):
    with context as value:
        yield value


import fastapi.concurrency
import fastapi.dependencies.utils
import fastapi.routing
import starlette.concurrency

fastapi.concurrency.run_in_threadpool = inline
fastapi.concurrency.contextmanager_in_threadpool = inline_context
fastapi.dependencies.utils.run_in_threadpool = inline
fastapi.dependencies.utils.contextmanager_in_threadpool = inline_context
fastapi.routing.run_in_threadpool = inline
starlette.concurrency.run_in_threadpool = inline

from alembic import command
from alembic.config import Config

existed = Path("/elip-intelligence-lab-data/elip.db").exists()
configuration = Config("/app/alembic.ini")
configuration.set_main_option("script_location", "/app/migrations")
command.upgrade(configuration, "head")

from app.db import SessionLocal, engine
from app.main import app, canonical
from app.seed import seed

with SessionLocal.begin() as session:
    seed(session)
    if not existed:
        canonical(session, "demo")


def checkpoint():
    with engine.connect() as connection:
        connection.exec_driver_sql("PRAGMA wal_checkpoint(TRUNCATE)")


async def request_json(request):
    data = json.loads(request)
    url = urlsplit(data["path"])
    sent, output, status = False, [], 500

    async def receive():
        nonlocal sent
        if not sent:
            sent = True
            return {
                "type": "http.request",
                "body": json.dumps(data["body"]).encode() if data.get("body") is not None else b"",
                "more_body": False,
            }
        await asyncio.Event().wait()

    async def send(message):
        nonlocal status
        if message["type"] == "http.response.start":
            status = message["status"]
        elif message["type"] == "http.response.body":
            output.append(message.get("body", b""))

    scope = {
        "type": "http",
        "asgi": {"version": "3.0", "spec_version": "2.3"},
        "http_version": "1.1",
        "method": data["method"],
        "scheme": "https",
        "path": url.path,
        "raw_path": url.path.encode(),
        "query_string": url.query.encode(),
        "root_path": "",
        "headers": [(b"content-type", b"application/json")],
        "client": ("browser", 0),
        "server": ("browser", 443),
    }
    await app(scope, receive, send)
    checkpoint()
    return json.dumps({"status": status, "data": json.loads(b"".join(output))})


checkpoint()
