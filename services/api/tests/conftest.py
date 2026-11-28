import os
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker

from app.config import settings
from app.db import Base, make_engine, session_dependency
from app.main import app, limits, tenant
from app.seed import seed


@pytest.fixture(scope="session")
def factory(tmp_path_factory):
    url = os.environ.get("TEST_DATABASE_URL")
    engine = make_engine(url or f"sqlite:///{tmp_path_factory.mktemp('elip') / 'test.db'}")
    if engine.dialect.name == "postgresql":
        from sqlalchemy import text

        with engine.begin() as connection:
            connection.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
    Base.metadata.create_all(engine)
    maker = sessionmaker(engine, expire_on_commit=False)
    with maker.begin() as session:
        seed(session)
    yield maker
    engine.dispose()


@pytest.fixture
def user_id():
    return "test-" + str(uuid4())


@pytest.fixture
def db(factory, user_id):
    with factory() as session:
        seed(session, user_id)
        session.commit()
        yield session
        session.rollback()


@pytest.fixture
def client(db, user_id):
    def connection():
        try:
            yield db
            db.commit()
        except Exception:
            db.rollback()
            raise

    app.dependency_overrides[session_dependency] = connection
    app.dependency_overrides[tenant] = lambda: user_id
    limits.clear()
    settings().rate_limit_per_minute = 10000
    # No lifespan: the test database was migrated/seeded above; never touch the developer database.
    test_client = TestClient(app, raise_server_exceptions=False)
    yield test_client
    test_client.close()
    app.dependency_overrides.clear()
