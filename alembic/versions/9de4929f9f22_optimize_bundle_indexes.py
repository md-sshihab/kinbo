
"""optimize bundle indexes

Revision ID: 9de4929f9f22
Revises: 03b2457a0268
"""

from typing import Sequence, Union

from alembic import op


revision: str = "9de4929f9f22"
down_revision: Union[str, Sequence[str], None] = "03b2457a0268"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.drop_index(
        "ix_bundle_items_bundle_id",
        table_name="bundle_items",
        schema="sales_agent",
    )

    op.create_index(
        "ix_product_bundles_created_at",
        "product_bundles",
        ["created_at"],
        schema="sales_agent",
        postgresql_ops={"created_at": "DESC"},
    )

    op.create_index(
        "ix_product_bundles_active_created",
        "product_bundles",
        ["created_at"],
        schema="sales_agent",
        postgresql_where="is_active IS TRUE",
        postgresql_ops={"created_at": "DESC"},
    )


def downgrade() -> None:
    op.drop_index(
        "ix_product_bundles_active_created",
        table_name="product_bundles",
        schema="sales_agent",
    )

    op.drop_index(
        "ix_product_bundles_created_at",
        table_name="product_bundles",
        schema="sales_agent",
    )

    op.create_index(
        "ix_bundle_items_bundle_id",
        "bundle_items",
        ["bundle_id"],
        schema="sales_agent",
    )
