"""Developer utility: freeze initial metadata into explicit Alembic operations."""
from pathlib import Path

from alembic.autogenerate import compare_metadata, produce_migrations, render_python_code
from alembic.migration import MigrationContext
from sqlalchemy import create_engine

from app import models  # noqa: F401
from app.db import Base

with create_engine("sqlite://").connect() as connection:
    context = MigrationContext.configure(connection)
    assert compare_metadata(context, Base.metadata)
    migration = produce_migrations(context, Base.metadata)
    upgrade = render_python_code(migration.upgrade_ops)
    downgrade = render_python_code(migration.downgrade_ops)
header = '''"""Initial relational schema, vector extension and full-text indexes."""
from alembic import op
import sqlalchemy as sa
from pgvector.sqlalchemy import Vector

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    if op.get_bind().dialect.name == "postgresql":
        op.execute("CREATE EXTENSION IF NOT EXISTS vector")
'''
upgrade = upgrade.replace("pgvector.sqlalchemy.vector.VECTOR(dim=128)", "Vector(128)")
footer = '''
    if op.get_bind().dialect.name == "postgresql":
        op.execute("CREATE INDEX ix_jobs_fts ON jobs USING gin(to_tsvector('english', search_text))")
        op.execute("CREATE INDEX ix_jobs_vector ON job_embeddings USING hnsw (embedding vector_cosine_ops)")


def downgrade():
'''
target = Path(__file__).resolve().parents[1] / "services/api/migrations/versions/0001_foundation.py"
target.write_text(header + upgrade + footer + downgrade + "\n", encoding="utf-8")
print("Frozen explicit migration; review generated operations before committing.")
