"""Add secure device enrollment and agent credentials.

Revision ID: c71d82e903af
Revises: b6e4a82d91c0
"""

from alembic import op
import sqlalchemy as sa

revision = "c71d82e903af"
down_revision = "b6e4a82d91c0"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "device_enrollment_tokens",
        sa.Column(
            "id", sa.UUID(), primary_key=True,
            server_default=sa.text("gen_random_uuid()"),
        ),
        sa.Column(
            "organization_id", sa.UUID(),
            sa.ForeignKey("organizations.id"), nullable=False,
        ),
        sa.Column("token_hash", sa.String(64), nullable=False, unique=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True),
            nullable=False, server_default=sa.text("now()"),
        ),
        sa.Column("used_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
    )

    op.create_table(
        "device_credentials",
        sa.Column(
            "id", sa.UUID(), primary_key=True,
            server_default=sa.text("gen_random_uuid()"),
        ),
        sa.Column(
            "device_id", sa.UUID(),
            sa.ForeignKey("devices.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("token_hash", sa.String(64), nullable=False, unique=True),
        sa.Column(
            "created_at", sa.DateTime(timezone=True),
            nullable=False, server_default=sa.text("now()"),
        ),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.UniqueConstraint("device_id"),
    )

    op.create_index(
        "ix_device_enrollment_tokens_organization",
        "device_enrollment_tokens",
        ["organization_id"],
    )


def downgrade() -> None:
    op.drop_index(
        "ix_device_enrollment_tokens_organization",
        table_name="device_enrollment_tokens",
    )
    op.drop_table("device_credentials")
    op.drop_table("device_enrollment_tokens")
