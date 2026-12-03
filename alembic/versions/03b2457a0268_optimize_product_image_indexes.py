
"""optimize product image indexes

Revision ID: 03b2457a0268
Revises: 39cb10e4b5aa
"""

from typing import Sequence, Union

from alembic import op


revision: str = "03b2457a0268"
down_revision: Union[str, Sequence[str], None] = "39cb10e4b5aa"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.drop_index(
        "ix_product_images_product_id",
        table_name="product_images",
        schema="sales_agent",
    )

    op.create_index(
        "ix_product_images_product_sort_created",
        "product_images",
        ["product_id", "sort_order", "created_at"],
        schema="sales_agent",
    )

    op.create_index(
        "ix_product_images_primary",
        "product_images",
        ["product_id"],
        schema="sales_agent",
        postgresql_where="is_primary IS TRUE",
    )


def downgrade() -> None:
    op.drop_index(
        "ix_product_images_primary",
        table_name="product_images",
        schema="sales_agent",
    )

    op.drop_index(
        "ix_product_images_product_sort_created",
        table_name="product_images",
        schema="sales_agent",
    )

    op.create_index(
        "ix_product_images_product_id",
        "product_images",
        ["product_id"],
        schema="sales_agent",
    )
