from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect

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
    engine.dispose()
    command.downgrade(config, "base")
    engine = create_engine(url)
    assert "preferences" not in inspect(engine).get_table_names()
    engine.dispose()
    command.upgrade(config, "head")
