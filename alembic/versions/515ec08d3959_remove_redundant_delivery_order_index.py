"""remove redundant delivery order index

Revision ID: 515ec08d3959
Revises: 8b346409db10
"""

from typing import Sequence, Union

from alembic import op


revision: str = "515ec08d3959"
down_revision: Union[str, Sequence[str], None] = "8b346409db10"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.drop_index(
        "ix_deliveries_order_id",
        table_name="deliveries",
        schema="sales_agent",
    )


def downgrade() -> None:
    op.create_index(
        "ix_deliveries_order_id",
        "deliveries",
        ["order_id"],
        schema="sales_agent",
    )