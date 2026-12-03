"""remove redundant cart item cart index

Revision ID: 25673b82c12f
Revises: e9a03160796c
"""

from typing import Sequence, Union

from alembic import op


revision: str = "25673b82c12f"
down_revision: Union[str, Sequence[str], None] = "e9a03160796c"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.drop_index(
        "ix_cart_items_cart_id",
        table_name="cart_items",
        schema="sales_agent",
    )


def downgrade() -> None:
    op.create_index(
        "ix_cart_items_cart_id",
        "cart_items",
        ["cart_id"],
        schema="sales_agent",
    )