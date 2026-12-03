"""optimize recently viewed history index

Revision ID: 569a048d258c
Revises: bc311c5549ba
"""

from typing import Sequence, Union

from alembic import op


revision: str = "569a048d258c"
down_revision: Union[str, Sequence[str], None] = "bc311c5549ba"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.drop_index(
        "ix_recently_viewed_products_user_id",
        table_name="recently_viewed_products",
        schema="sales_agent",
    )
    op.create_index(
        "ix_recently_viewed_user_viewed_at",
        "recently_viewed_products",
        ["user_id", "viewed_at"],
        schema="sales_agent",
        postgresql_ops={"viewed_at": "DESC"},
    )


def downgrade() -> None:
    op.drop_index(
        "ix_recently_viewed_user_viewed_at",
        table_name="recently_viewed_products",
        schema="sales_agent",
    )
    op.create_index(
        "ix_recently_viewed_products_user_id",
        "recently_viewed_products",
        ["user_id"],
        schema="sales_agent",
    )