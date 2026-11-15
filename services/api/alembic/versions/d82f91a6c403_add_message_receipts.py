"""Add device receipt and display timestamps.

Revision ID: d82f91a6c403
Revises: c71d82e903af
"""

from alembic import op
import sqlalchemy as sa

revision = "d82f91a6c403"
down_revision = "c71d82e903af"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "message_recipients",
        sa.Column(
            "received_at",
            sa.DateTime(timezone=True),
            nullable=True,
        ),
    )
    op.add_column(
        "message_recipients",
        sa.Column(
            "displayed_at",
            sa.DateTime(timezone=True),
            nullable=True,
        ),
    )


def downgrade() -> None:
    op.drop_column("message_recipients", "displayed_at")
    op.drop_column("message_recipients", "received_at")
