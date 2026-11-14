"""Add message lifecycle and author.

Revision ID: a9c21e4f8b30
Revises: f087761bcb52
"""

from alembic import op
import sqlalchemy as sa


revision = "a9c21e4f8b30"
down_revision = "f087761bcb52"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "messages",
        sa.Column(
            "status",
            sa.String(20),
            nullable=False,
            server_default="draft",
        ),
    )

    op.add_column(
        "messages",
        sa.Column(
            "published_at",
            sa.DateTime(timezone=True),
            nullable=True,
        ),
    )

    op.add_column(
        "messages",
        sa.Column(
            "created_by",
            sa.UUID(),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),
    )

    op.create_check_constraint(
        "messages_status_check",
        "messages",
        "status IN ('draft', 'published')",
    )

    op.create_check_constraint(
        "messages_publication_check",
        "messages",
        "(status = 'draft' AND published_at IS NULL) "
        "OR (status = 'published' AND published_at IS NOT NULL)",
    )

    op.create_index(
        "ix_messages_organization_status_created",
        "messages",
        ["organization_id", "status", "created_at"],
    )


def downgrade() -> None:
    op.drop_index(
        "ix_messages_organization_status_created",
        table_name="messages",
    )

    op.drop_constraint(
        "messages_publication_check",
        "messages",
        type_="check",
    )

    op.drop_constraint(
        "messages_status_check",
        "messages",
        type_="check",
    )

    op.drop_column("messages", "created_by")
    op.drop_column("messages", "published_at")
    op.drop_column("messages", "status")
