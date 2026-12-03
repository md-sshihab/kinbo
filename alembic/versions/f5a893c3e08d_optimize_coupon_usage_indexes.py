"""optimize coupon usage indexes

Revision ID: f5a893c3e08d
Revises: 4f0055aac407
"""

from typing import Sequence, Union

from alembic import op


revision: str = "f5a893c3e08d"
down_revision: Union[str, Sequence[str], None] = "4f0055aac407"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.drop_index(
        "ix_coupon_usages_coupon_id",
        table_name="coupon_usages",
        schema="sales_agent",
    )
    op.drop_index(
        "ix_coupon_usages_order_id",
        table_name="coupon_usages",
        schema="sales_agent",
    )

    op.create_index(
        "ix_coupon_usages_coupon_user",
        "coupon_usages",
        ["coupon_id", "user_id"],
        schema="sales_agent",
    )


def downgrade() -> None:
    op.drop_index(
        "ix_coupon_usages_coupon_user",
        table_name="coupon_usages",
        schema="sales_agent",
    )

    op.create_index(
        "ix_coupon_usages_coupon_id",
        "coupon_usages",
        ["coupon_id"],
        schema="sales_agent",
    )
    op.create_index(
        "ix_coupon_usages_order_id",
        "coupon_usages",
        ["order_id"],
        schema="sales_agent",
    )