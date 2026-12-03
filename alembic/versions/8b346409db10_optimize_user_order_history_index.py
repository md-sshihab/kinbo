"""optimize user order history index

Revision ID: 8b346409db10
Revises: a8a3e1dce00b
Create Date: 2026-12-02 17:57:35.974754
"""

from typing import Sequence, Union

from alembic import op


revision: str = "8b346409db10"
down_revision: Union[str, Sequence[str], None] = "a8a3e1dce00b"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_index(
        "ix_orders_user_created_at",
        "orders",
        ["user_id", "created_at"],
        schema="sales_agent",
        postgresql_ops={"created_at": "DESC"},
    )

    op.drop_index(
        "ix_orders_user_id",
        table_name="orders",
        schema="sales_agent",
    )


def downgrade() -> None:
    op.create_index(
        "ix_orders_user_id",
        "orders",
        ["user_id"],
        schema="sales_agent",
    )

    op.drop_index(
        "ix_orders_user_created_at",
        table_name="orders",
        schema="sales_agent",
    )