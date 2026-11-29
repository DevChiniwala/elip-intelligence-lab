from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, func, inspect, select

from app.config import settings


def test_migration_upgrade_downgrade_and_reupgrade(tmp_path, monkeypatch):
    url = f"sqlite:///{tmp_path / 'migration.db'}"
    monkeypatch.setattr(settings(), "database_url", url)
    config = Config("alembic.ini")
    command.upgrade(config, "head")
    engine = create_engine(url)
    assert "preference_versions" in inspect(engine).get_table_names()
    assert "application_events" in inspect(engine).get_table_names()
    assert "job_embeddings" in inspect(engine).get_table_names()
    assert "resume_reviews" in inspect(engine).get_table_names()
    assert "career_items" in inspect(engine).get_table_names()
    assert "career_item_versions" in inspect(engine).get_table_names()
    assert "memory_documents" in inspect(engine).get_table_names()
    assert {
        "interview_meetings",
        "introduction_requests",
        "introduction_events",
        "notification_deliveries",
    } <= set(inspect(engine).get_table_names())
    engine.dispose()
    command.downgrade(config, "base")
    engine = create_engine(url)
    assert "preferences" not in inspect(engine).get_table_names()
    engine.dispose()
    command.upgrade(config, "head")


def test_follow_up_migration_preserves_existing_tracker(tmp_path, monkeypatch):
    from sqlalchemy.orm import Session

    from app import applications
    from app.models import Application, InterviewMeeting
    from app.schemas import ApplicationInput
    from app.seed import seed

    url = f"sqlite:///{tmp_path / 'tracker-before-follow-ups.db'}"
    monkeypatch.setattr(settings(), "database_url", url)
    config = Config("alembic.ini")
    command.upgrade(config, "0003")
    engine = create_engine(url)
    with Session(engine) as session:
        seed(session, "existing-follow-up-test")
        before = applications.create(session, "existing-follow-up-test", ApplicationInput(job_id="syn-030"))
        session.commit()
    command.upgrade(config, "head")
    with Session(engine) as session:
        after = session.get(Application, before["id"])
        assert after.version == before["version"] and after.original_match == before["original_match"]
        assert after.status == "saved"
        assert session.scalar(select(func.count(InterviewMeeting.id))) == 0
    engine.dispose()


def test_resume_migration_preserves_existing_memory(tmp_path, monkeypatch):
    from sqlalchemy.orm import Session

    from app import memory
    from app.models import PreferenceVersion
    from app.seed import seed
    from tests.test_memory import location

    url = f"sqlite:///{tmp_path / 'existing.db'}"
    monkeypatch.setattr(settings(), "database_url", url)
    config = Config("alembic.ini")
    command.upgrade(config, "0001")
    engine = create_engine(url)
    with Session(engine) as session:
        seed(session, "existing-synthetic")
        pref = memory.apply(session, "existing-synthetic", [location()], 0)[0]
        version_id = pref["version_id"]
        session.commit()
    command.upgrade(config, "head")
    with Session(engine) as session:
        assert session.get(PreferenceVersion, version_id).value == ["remote"]
        assert memory.revision(session, "existing-synthetic") == 1
        assert "resume_reviews" in inspect(engine).get_table_names()
    engine.dispose()
