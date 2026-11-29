"""Reproducible original follow-up fixture; never sends external introductions."""

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "services/api"))


def main():
    from sqlalchemy.orm import Session

    from app import applications, introduction_evaluations
    from app.db import Base, make_engine, uid
    from app.schemas import ApplicationInput, TransitionInput
    from app.seed import seed

    parser = argparse.ArgumentParser()
    parser.add_argument("--database", default="sqlite:///:memory:")
    parser.add_argument("--output", default=str(ROOT / "evals/follow-up-results.json"))
    args = parser.parse_args()
    engine = make_engine(args.database)
    if engine.dialect.name == "postgresql":
        from sqlalchemy import text

        with engine.begin() as connection:
            connection.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        owner = "follow-up-eval-" + uid()
        seed(session, owner)
        app = applications.create(session, owner, ApplicationInput(job_id="syn-030"))
        app = applications.transition(
            session,
            owner,
            app["id"],
            TransitionInput(
                new_status="applied", expected_version=1, idempotency_key=uid()
            ),
        )
        data = introduction_evaluations.run(session, owner, app["id"])
        data["database"] = engine.dialect.name
        assert data["cases"] == 8 and data["passed"] == 8, data
        session.rollback()
    engine.dispose()
    Path(args.output).parent.mkdir(parents=True, exist_ok=True)
    Path(args.output).write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(data))


if __name__ == "__main__":
    main()
