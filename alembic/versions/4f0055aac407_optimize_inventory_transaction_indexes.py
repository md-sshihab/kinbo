"""optimize inventory transaction indexes

Revision ID: 4f0055aac407
Revises: 569a048d258c
"""

from typing import Sequence, Union

from alembic import op


revision: str = "4f0055aac407"
down_revision: Union[str, Sequence[str], None] = "569a048d258c"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.drop_index(
        "ix_inventory_transactions_product_id",
        table_name="inventory_transactions",
        schema="sales_agent",
    )

    op.create_index(
        "ix_inventory_transactions_product_created_at",
        "inventory_transactions",
        ["product_id", "created_at"],
        schema="sales_agent",
        postgresql_ops={"created_at": "DESC"},
    )

    op.create_index(
        "ix_inventory_transactions_created_at",
        "inventory_transactions",
        ["created_at"],
        schema="sales_agent",
        postgresql_ops={"created_at": "DESC"},
    )


def downgrade() -> None:
    op.drop_index(
        "ix_inventory_transactions_created_at",
        table_name="inventory_transactions",
        schema="sales_agent",
    )
    op.drop_index(
        "ix_inventory_transactions_product_created_at",
        table_name="inventory_transactions",
        schema="sales_agent",
    )

    op.create_index(
        "ix_inventory_transactions_product_id",
        "inventory_transactions",
        ["product_id"],
        schema="sales_agent",
    )