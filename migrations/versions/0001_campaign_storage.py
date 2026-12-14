"""Create campaign, ingestion batch, and failure tables.

Revision ID: 0001_campaign_storage
Revises:
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0001_campaign_storage"
down_revision = None
branch_labels = None
depends_on = None

channel_enum = postgresql.ENUM(
    "paid_social",
    "search",
    "display",
    "email",
    "sms",
    "video",
    "affiliate",
    "other",
    name="campaign_channel",
    create_type=False,
)
objective_enum = postgresql.ENUM(
    "awareness",
    "consideration",
    "conversion",
    "retention",
    name="campaign_objective",
    create_type=False,
)
json_type = sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), "postgresql")


def upgrade() -> None:
    channel_enum.create(op.get_bind(), checkfirst=True)
    objective_enum.create(op.get_bind(), checkfirst=True)
    op.create_table(
        "ingestion_batches",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("received_count", sa.Integer(), nullable=False),
        sa.Column("succeeded_count", sa.Integer(), nullable=False),
        sa.Column("failed_count", sa.Integer(), nullable=False),
        sa.Column("skipped_count", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.CheckConstraint("succeeded_count >= 0", name="ck_batches_succeeded_nonnegative"),
        sa.CheckConstraint("failed_count >= 0", name="ck_batches_failed_nonnegative"),
        sa.CheckConstraint("skipped_count >= 0", name="ck_batches_skipped_nonnegative"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "campaigns",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("source_key", sa.String(length=64), nullable=False),
        sa.Column("raw_data", json_type, nullable=False),
        sa.Column("normalized_channel", channel_enum, nullable=False),
        sa.Column("objective", objective_enum, nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("health_score", sa.Integer(), nullable=False),
        sa.Column("health_rationale", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.CheckConstraint(
            "health_score >= 0 AND health_score <= 100", name="ck_campaign_health_score"
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("source_key"),
    )
    op.create_index("ix_campaigns_source_key", "campaigns", ["source_key"], unique=True)
    op.create_index("ix_campaigns_normalized_channel", "campaigns", ["normalized_channel"])
    op.create_index("ix_campaigns_health_score", "campaigns", ["health_score"])
    op.create_table(
        "ingestion_failures",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("batch_id", sa.Uuid(), nullable=False),
        sa.Column("row_index", sa.Integer(), nullable=False),
        sa.Column("source_key", sa.String(length=64), nullable=True),
        sa.Column("error", sa.String(length=1000), nullable=False),
        sa.Column("raw_data", json_type, nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.ForeignKeyConstraint(["batch_id"], ["ingestion_batches.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_ingestion_failures_batch_id", "ingestion_failures", ["batch_id"])


def downgrade() -> None:
    op.drop_index("ix_ingestion_failures_batch_id", table_name="ingestion_failures")
    op.drop_table("ingestion_failures")
    op.drop_index("ix_campaigns_health_score", table_name="campaigns")
    op.drop_index("ix_campaigns_normalized_channel", table_name="campaigns")
    op.drop_index("ix_campaigns_source_key", table_name="campaigns")
    op.drop_table("campaigns")
    op.drop_table("ingestion_batches")
    objective_enum.drop(op.get_bind(), checkfirst=True)
    channel_enum.drop(op.get_bind(), checkfirst=True)
