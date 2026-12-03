"""optimize notification indexes

Revision ID: bc311c5549ba
Revises: 0fdffe5e7a47
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op


revision: str = "bc311c5549ba"
down_revision: Union[str, Sequence[str], None] = "0fdffe5e7a47"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.drop_index(
        "ix_notifications_user_id",
        table_name="notifications",
        schema="sales_agent",
    )
    op.drop_index(
        "ix_notifications_is_read",
        table_name="notifications",
        schema="sales_agent",
    )
    op.drop_index(
        "ix_notifications_notification_type",
        table_name="notifications",
        schema="sales_agent",
    )

    op.create_index(
        "ix_notifications_user_created_at",
        "notifications",
        ["user_id", "created_at"],
        schema="sales_agent",
        postgresql_ops={"created_at": "DESC"},
    )

    op.create_index(
        "ix_notifications_unread_user",
        "notifications",
        ["user_id"],
        schema="sales_agent",
        postgresql_where=sa.text("is_read = false"),
    )


def downgrade() -> None:
    op.drop_index(
        "ix_notifications_unread_user",
        table_name="notifications",
        schema="sales_agent",
    )
    op.drop_index(
        "ix_notifications_user_created_at",
        table_name="notifications",
        schema="sales_agent",
    )

    op.create_index(
        "ix_notifications_user_id",
        "notifications",
        ["user_id"],
        schema="sales_agent",
    )
    op.create_index(
        "ix_notifications_is_read",
        "notifications",
        ["is_read"],
        schema="sales_agent",
    )
    op.create_index(
        "ix_notifications_notification_type",
        "notifications",
        ["notification_type"],
        schema="sales_agent",
    )