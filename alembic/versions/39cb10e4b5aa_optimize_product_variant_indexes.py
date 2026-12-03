
"""optimize product variant indexes

Revision ID: 39cb10e4b5aa
Revises: 2682d83f155f
Create Date: 2026-12-03 04:31:36.980271
"""

from typing import Sequence, Union

from alembic import op


revision: str = "39cb10e4b5aa"
down_revision: Union[str, Sequence[str], None] = "2682d83f155f"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.drop_index(
        "ix_product_variants_product_id",
        table_name="product_variants",
        schema="sales_agent",
    )

    op.create_index(
        "ix_product_variants_product_created",
        "product_variants",
        ["product_id", "created_at"],
        schema="sales_agent",
        postgresql_ops={"created_at": "DESC"},
    )


def downgrade() -> None:
    op.drop_index(
        "ix_product_variants_product_created",
        table_name="product_variants",
        schema="sales_agent",
    )

    op.create_index(
        "ix_product_variants_product_id",
        "product_variants",
        ["product_id"],
        schema="sales_agent",
    )
