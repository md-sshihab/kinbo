
"""add bundle support to cart and orders

Revision ID: 8b01d5c111e8
Revises: bba397047400
Create Date: 2026-11-30 18:14:22.728183
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "8b01d5c111e8"
down_revision: Union[str, Sequence[str], None] = "bba397047400"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Cart item bundle support
    op.add_column(
        "cart_items",
        sa.Column("bundle_id", sa.Uuid(), nullable=True),
    )

    op.alter_column(
        "cart_items",
        "product_id",
        existing_type=sa.UUID(),
        nullable=True,
    )

    op.drop_constraint(
        "uq_cart_item_cart_product_variant",
        "cart_items",
        type_="unique",
    )

    op.create_index(
        "ix_cart_items_bundle_id",
        "cart_items",
        ["bundle_id"],
        unique=False,
    )

    op.create_unique_constraint(
        "uq_cart_item_cart_product_variant_bundle",
        "cart_items",
        ["cart_id", "product_id", "variant_id", "bundle_id"],
        postgresql_nulls_not_distinct=True,
    )

    op.create_check_constraint(
        "cart_item_product_or_bundle_required",
        "cart_items",
        """
        (
            product_id IS NOT NULL
            AND bundle_id IS NULL
        )
        OR
        (
            product_id IS NULL
            AND bundle_id IS NOT NULL
            AND variant_id IS NULL
        )
        """,
    )

    op.create_foreign_key(
        "fk_cart_items_bundle_id_product_bundles",
        "cart_items",
        "product_bundles",
        ["bundle_id"],
        ["id"],
        ondelete="RESTRICT",
    )

    # Order item bundle snapshots
    op.add_column(
        "order_items",
        sa.Column("bundle_id", sa.Uuid(), nullable=True),
    )

    op.add_column(
        "order_items",
        sa.Column("bundle_name", sa.String(length=255), nullable=True),
    )

    op.create_index(
        "ix_order_items_bundle_id",
        "order_items",
        ["bundle_id"],
        unique=False,
    )

    op.create_foreign_key(
        "fk_order_items_bundle_id_product_bundles",
        "order_items",
        "product_bundles",
        ["bundle_id"],
        ["id"],
        ondelete="SET NULL",
    )

    # Order bundle discount
    op.add_column(
        "orders",
        sa.Column(
            "bundle_discount_amount",
            sa.Numeric(precision=12, scale=2),
            server_default="0.00",
            nullable=False,
        ),
    )


def downgrade() -> None:
    # Order bundle discount
    op.drop_column("orders", "bundle_discount_amount")

    # Order item bundle support
    op.drop_constraint(
        "fk_order_items_bundle_id_product_bundles",
        "order_items",
        type_="foreignkey",
    )

    op.drop_index(
        "ix_order_items_bundle_id",
        table_name="order_items",
    )

    op.drop_column("order_items", "bundle_name")
    op.drop_column("order_items", "bundle_id")

    # Cart item bundle support
    op.drop_constraint(
        "fk_cart_items_bundle_id_product_bundles",
        "cart_items",
        type_="foreignkey",
    )

    op.drop_constraint(
        "cart_item_product_or_bundle_required",
        "cart_items",
        type_="check",
    )

    op.drop_constraint(
        "uq_cart_item_cart_product_variant_bundle",
        "cart_items",
        type_="unique",
    )

    op.drop_index(
        "ix_cart_items_bundle_id",
        table_name="cart_items",
    )

    op.create_unique_constraint(
        "uq_cart_item_cart_product_variant",
        "cart_items",
        ["cart_id", "product_id", "variant_id"],
        postgresql_nulls_not_distinct=True,
    )

    op.alter_column(
        "cart_items",
        "product_id",
        existing_type=sa.UUID(),
        nullable=False,
    )

    op.drop_column("cart_items", "bundle_id")
