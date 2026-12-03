"""optimize wishlist user history index

Revision ID: 0fdffe5e7a47
Revises: 25673b82c12f
"""

from typing import Sequence, Union

from alembic import op


revision: str = "0fdffe5e7a47"
down_revision: Union[str, Sequence[str], None] = "25673b82c12f"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.drop_index(
        "ix_wishlists_user_id",
        table_name="wishlists",
        schema="sales_agent",
    )
    op.create_index(
        "ix_wishlists_user_created_at",
        "wishlists",
        ["user_id", "created_at"],
        schema="sales_agent",
        postgresql_ops={"created_at": "DESC"},
    )


def downgrade() -> None:
    op.drop_index(
        "ix_wishlists_user_created_at",
        table_name="wishlists",
        schema="sales_agent",
    )
    op.create_index(
        "ix_wishlists_user_id",
        "wishlists",
        ["user_id"],
        schema="sales_agent",
    )