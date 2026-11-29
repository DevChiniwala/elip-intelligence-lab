"""Execute v3 synthetic probes in an isolated database, without retaining fixture users."""

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "services/api"))


def main():
    from app import evaluations, memory_evaluations
    from app.db import Base, make_engine
    from app.seed import seed
    from sqlalchemy.orm import Session

    parser = argparse.ArgumentParser()
    parser.add_argument("--database", default="sqlite:///:memory:")
    parser.add_argument("--scale", action="store_true")
    parser.add_argument("--output", default=str(ROOT / "evals/memory-v3-results.json"))
    args = parser.parse_args()
    engine = make_engine(args.database)
    if engine.dialect.name == "postgresql":
        from sqlalchemy import text

        with engine.begin() as connection:
            connection.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        seed(session)
        session.commit()
        before = session.begin_nested()
        data = evaluations.run(session, "demo")
        if args.scale:
            data["memory_v3"]["scale"] = memory_evaluations.scale(session)
            measured = data["memory_v3"]["scale"]
            assert measured["complete"] and measured["indexed_documents"] == measured["expected_documents"]
            assert measured["specific_item_recalled"] and measured["old_message_recalled"] and measured["unknown_query_empty"]
        before.rollback()
        data["database"] = engine.dialect.name
        data["measurement_scope"] = (
            "Local synthetic execution; no live provider or vendor-product claims."
        )
        Path(args.output).parent.mkdir(parents=True, exist_ok=True)
        Path(args.output).write_text(
            json.dumps(data, indent=2) + "\n", encoding="utf-8"
        )
        print(
            json.dumps(
                {
                    "output": args.output,
                    "database": engine.dialect.name,
                    "extraction": {
                        key: value
                        for key, value in data["memory_v3"]["extraction"].items()
                        if key != "details"
                    },
                    "recall": {
                        key: value
                        for key, value in data["memory_v3"]["recall"].items()
                        if key != "details"
                    },
                    "scale": data["memory_v3"].get("scale"),
                }
            )
        )
    engine.dispose()


if __name__ == "__main__":
    main()
