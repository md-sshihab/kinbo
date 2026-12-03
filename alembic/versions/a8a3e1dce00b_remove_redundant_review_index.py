"""remove redundant review index

Revision ID: a8a3e1dce00b
Revises: eca422a09134
Create Date: 2026-12-02 17:31:11.589131
"""

from typing import Sequence, Union

from alembic import op


revision: str = "a8a3e1dce00b"
down_revision: Union[str, Sequence[str], None] = "eca422a09134"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.drop_index(
        "ix_reviews_order_item_id",
        table_name="reviews",
        schema="sales_agent",
    )


def downgrade() -> None:
    op.create_index(
        "ix_reviews_order_item_id",
        "reviews",
        ["order_item_id"],
        unique=False,
        schema="sales_agent",
    )