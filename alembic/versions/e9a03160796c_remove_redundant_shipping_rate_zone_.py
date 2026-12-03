"""remove redundant shipping rate zone index

Revision ID: e9a03160796c
Revises: 515ec08d3959
"""

from typing import Sequence, Union

from alembic import op


revision: str = "e9a03160796c"
down_revision: Union[str, Sequence[str], None] = "515ec08d3959"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.drop_index(
        "ix_shipping_rates_zone_id",
        table_name="shipping_rates",
        schema="sales_agent",
    )


def downgrade() -> None:
    op.create_index(
        "ix_shipping_rates_zone_id",
        "shipping_rates",
        ["zone_id"],
        schema="sales_agent",
    )