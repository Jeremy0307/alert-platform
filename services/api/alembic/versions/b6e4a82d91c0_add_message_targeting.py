"""Add device groups and message targeting.

Revision ID: b6e4a82d91c0
Revises: a9c21e4f8b30
"""

from alembic import op
import sqlalchemy as sa


revision = "b6e4a82d91c0"
down_revision = "a9c21e4f8b30"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "messages",
        sa.Column(
            "target_type",
            sa.String(20),
            nullable=False,
            server_default="all",
        ),
    )

    op.create_check_constraint(
        "messages_target_type_check",
        "messages",
        "target_type IN ('all', 'groups', 'devices')",
    )

    op.create_unique_constraint(
        "uq_devices_org_id",
        "devices",
        ["organization_id", "id"],
    )

    op.create_unique_constraint(
        "uq_messages_org_id",
        "messages",
        ["organization_id", "id"],
    )

    op.create_table(
        "device_groups",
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
        sa.Column("name", sa.String(200), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.UniqueConstraint(
            "organization_id",
            "name",
            name="uq_device_groups_org_name",
        ),
        sa.UniqueConstraint(
            "organization_id",
            "id",
            name="uq_device_groups_org_id",
        ),
    )

    op.create_table(
        "device_group_members",
        sa.Column("organization_id", sa.UUID(), nullable=False),
        sa.Column("group_id", sa.UUID(), nullable=False),
        sa.Column("device_id", sa.UUID(), nullable=False),
        sa.ForeignKeyConstraint(
            ["organization_id", "group_id"],
            ["device_groups.organization_id", "device_groups.id"],
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "device_id"],
            ["devices.organization_id", "devices.id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("group_id", "device_id"),
    )

    op.create_table(
        "message_targets",
        sa.Column("organization_id", sa.UUID(), nullable=False),
        sa.Column("message_id", sa.UUID(), nullable=False),
        sa.Column("group_id", sa.UUID(), nullable=True),
        sa.Column("device_id", sa.UUID(), nullable=True),
        sa.ForeignKeyConstraint(
            ["organization_id", "message_id"],
            ["messages.organization_id", "messages.id"],
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "group_id"],
            ["device_groups.organization_id", "device_groups.id"],
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "device_id"],
            ["devices.organization_id", "devices.id"],
        ),
        sa.CheckConstraint(
            "(group_id IS NOT NULL AND device_id IS NULL) "
            "OR (group_id IS NULL AND device_id IS NOT NULL)",
            name="message_targets_one_target_check",
        ),
        sa.UniqueConstraint(
            "message_id",
            "group_id",
            name="uq_message_targets_group",
        ),
        sa.UniqueConstraint(
            "message_id",
            "device_id",
            name="uq_message_targets_device",
        ),
    )

    op.create_table(
        "message_recipients",
        sa.Column("organization_id", sa.UUID(), nullable=False),
        sa.Column("message_id", sa.UUID(), nullable=False),
        sa.Column("device_id", sa.UUID(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "message_id"],
            ["messages.organization_id", "messages.id"],
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "device_id"],
            ["devices.organization_id", "devices.id"],
        ),
        sa.PrimaryKeyConstraint("message_id", "device_id"),
    )

    op.create_index(
        "ix_message_recipients_device",
        "message_recipients",
        ["organization_id", "device_id"],
    )


def downgrade() -> None:
    op.drop_index(
        "ix_message_recipients_device",
        table_name="message_recipients",
    )
    op.drop_table("message_recipients")
    op.drop_table("message_targets")
    op.drop_table("device_group_members")
    op.drop_table("device_groups")

    op.drop_constraint(
        "uq_messages_org_id",
        "messages",
        type_="unique",
    )
    op.drop_constraint(
        "uq_devices_org_id",
        "devices",
        type_="unique",
    )
    op.drop_constraint(
        "messages_target_type_check",
        "messages",
        type_="check",
    )
    op.drop_column("messages", "target_type")
