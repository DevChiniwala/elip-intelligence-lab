"""Separate follow-up requests, meetings, delivery and event history."""

import sqlalchemy as sa
from alembic import op

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "interview_meetings",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("user_id", sa.String(length=64), nullable=False),
        sa.Column("application_id", sa.String(length=36), nullable=False),
        sa.Column("previous_meeting_id", sa.String(length=36), nullable=True),
        sa.Column("starts_at", sa.DateTime(), nullable=False),
        sa.Column("ends_at", sa.DateTime(), nullable=False),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column("source", sa.String(length=30), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.CheckConstraint(
            "status IN ('scheduled','completed','cancelled','no_show')", name="ck_meeting_status"
        ),
        sa.CheckConstraint("ends_at > starts_at", name="ck_meeting_interval"),
        sa.ForeignKeyConstraint(["application_id"], ["applications.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["previous_meeting_id"], ["interview_meetings.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_interview_meetings_application_id"), "interview_meetings", ["application_id"], unique=False
    )
    op.create_index(op.f("ix_interview_meetings_user_id"), "interview_meetings", ["user_id"], unique=False)
    op.create_index(
        "uq_open_meeting",
        "interview_meetings",
        ["user_id", "application_id"],
        unique=True,
        sqlite_where=sa.text("status = 'scheduled'"),
        postgresql_where=sa.text("status = 'scheduled'"),
    )
    op.create_table(
        "introduction_requests",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("user_id", sa.String(length=64), nullable=False),
        sa.Column("application_id", sa.String(length=36), nullable=False),
        sa.Column("previous_meeting_id", sa.String(length=36), nullable=False),
        sa.Column("accepted_meeting_id", sa.String(length=36), nullable=True),
        sa.Column("proposed_start_at", sa.DateTime(), nullable=False),
        sa.Column("duration_minutes", sa.Integer(), nullable=False),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("response_reason", sa.String(length=1000), nullable=True),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.CheckConstraint("status IN ('pending','accepted','declined','cancelled')", name="ck_intro_status"),
        sa.CheckConstraint(
            "duration_minutes >= 15 AND duration_minutes <= 120 AND duration_minutes % 15 = 0",
            name="ck_intro_duration",
        ),
        sa.ForeignKeyConstraint(["accepted_meeting_id"], ["interview_meetings.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["application_id"], ["applications.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["previous_meeting_id"], ["interview_meetings.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("accepted_meeting_id"),
    )
    op.create_index(
        op.f("ix_introduction_requests_application_id"),
        "introduction_requests",
        ["application_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_introduction_requests_user_id"), "introduction_requests", ["user_id"], unique=False
    )
    op.create_index(
        "uq_pending_intro",
        "introduction_requests",
        ["user_id", "application_id"],
        unique=True,
        sqlite_where=sa.text("status = 'pending'"),
        postgresql_where=sa.text("status = 'pending'"),
    )
    op.create_table(
        "introduction_events",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("user_id", sa.String(length=64), nullable=False),
        sa.Column("application_id", sa.String(length=36), nullable=False),
        sa.Column("request_id", sa.String(length=36), nullable=True),
        sa.Column("meeting_id", sa.String(length=36), nullable=True),
        sa.Column("event_type", sa.String(length=30), nullable=False),
        sa.Column("actor", sa.String(length=30), nullable=False),
        sa.Column("previous_status", sa.String(length=16), nullable=True),
        sa.Column("new_status", sa.String(length=16), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("idempotency_key", sa.String(length=100), nullable=False),
        sa.Column("payload_hash", sa.String(length=64), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["application_id"], ["applications.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["meeting_id"], ["interview_meetings.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["request_id"], ["introduction_requests.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id", "idempotency_key"),
    )
    op.create_index(
        op.f("ix_introduction_events_application_id"), "introduction_events", ["application_id"], unique=False
    )
    op.create_index(
        op.f("ix_introduction_events_request_id"), "introduction_events", ["request_id"], unique=False
    )
    op.create_index(op.f("ix_introduction_events_user_id"), "introduction_events", ["user_id"], unique=False)
    op.create_table(
        "notification_deliveries",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("user_id", sa.String(length=64), nullable=False),
        sa.Column("request_id", sa.String(length=36), nullable=False),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column("channel", sa.String(length=20), nullable=False),
        sa.Column("attempts", sa.Integer(), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("last_error_code", sa.String(length=60), nullable=True),
        sa.Column("delivered_at", sa.DateTime(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.CheckConstraint(
            "status IN ('queued','delivered','failed','cancelled')", name="ck_delivery_status"
        ),
        sa.ForeignKeyConstraint(["request_id"], ["introduction_requests.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("request_id"),
    )
    op.create_index(
        op.f("ix_notification_deliveries_user_id"), "notification_deliveries", ["user_id"], unique=False
    )


def downgrade():
    op.drop_index(op.f("ix_notification_deliveries_user_id"), table_name="notification_deliveries")
    op.drop_table("notification_deliveries")
    op.drop_index(op.f("ix_introduction_events_user_id"), table_name="introduction_events")
    op.drop_index(op.f("ix_introduction_events_request_id"), table_name="introduction_events")
    op.drop_index(op.f("ix_introduction_events_application_id"), table_name="introduction_events")
    op.drop_table("introduction_events")
    op.drop_index(
        "uq_pending_intro",
        table_name="introduction_requests",
        sqlite_where=sa.text("status = 'pending'"),
        postgresql_where=sa.text("status = 'pending'"),
    )
    op.drop_index(op.f("ix_introduction_requests_user_id"), table_name="introduction_requests")
    op.drop_index(op.f("ix_introduction_requests_application_id"), table_name="introduction_requests")
    op.drop_table("introduction_requests")
    op.drop_index(
        "uq_open_meeting",
        table_name="interview_meetings",
        sqlite_where=sa.text("status = 'scheduled'"),
        postgresql_where=sa.text("status = 'scheduled'"),
    )
    op.drop_index(op.f("ix_interview_meetings_user_id"), table_name="interview_meetings")
    op.drop_index(op.f("ix_interview_meetings_application_id"), table_name="interview_meetings")
    op.drop_table("interview_meetings")
