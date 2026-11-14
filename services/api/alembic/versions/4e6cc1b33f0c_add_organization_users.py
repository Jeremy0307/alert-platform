"""Add organization users.

Revision ID: 4e6cc1b33f0c
Revises: debf1b67ee37
"""

from alembic import op
import sqlalchemy as sa


revision = "4e6cc1b33f0c"
down_revision = "debf1b67ee37"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column(
            "id",
            sa.UUID(),
            primary_key=True,
            server_default=sa.text("gen_random_uuid()"),
        ),
        sa.Column(
            "organization_id",
            sa.UUID(),
            sa.ForeignKey("organizations.id"),
            nullable=False,
        ),
        sa.Column(
            "email",
            sa.String(320),
            nullable=False,
        ),
        sa.Column(
            "password_hash",
            sa.Text(),
            nullable=False,
        ),
        sa.Column(
            "role",
            sa.String(20),
            nullable=False,
            server_default="admin",
        ),
        sa.Column(
            "is_active",
            sa.Boolean(),
            nullable=False,
            server_default=sa.true(),
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.CheckConstraint(
            "role IN ('owner', 'admin', 'viewer')",
            name="users_role_check",
        ),
        sa.UniqueConstraint(
            "organization_id",
            "email",
            name="uq_users_organization_email",
        ),
    )


def downgrade() -> None:
    op.drop_table("users")
