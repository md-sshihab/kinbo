"""optimize return history indexes

Revision ID: 38f1a6a43290
Revises: f5a893c3e08d
"""

from typing import Sequence, Union

from alembic import op


revision: str = "38f1a6a43290"
down_revision: Union[str, Sequence[str], None] = "f5a893c3e08d"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.drop_index(
        "ix_return_items_return_id",
        table_name="return_items",
        schema="sales_agent",
    )

    op.create_index(
        "ix_returns_user_created_at",
        "returns",
        ["user_id", "created_at"],
        schema="sales_agent",
        postgresql_ops={"created_at": "DESC"},
    )

    op.create_index(
        "ix_returns_created_at",
        "returns",
        ["created_at"],
        schema="sales_agent",
        postgresql_ops={"created_at": "DESC"},
    )


def downgrade() -> None:
    op.drop_index(
        "ix_returns_created_at",
        table_name="returns",
        schema="sales_agent",
    )
    op.drop_index(
        "ix_returns_user_created_at",
        table_name="returns",
        schema="sales_agent",
    )

    op.create_index(
        "ix_return_items_return_id",
        "return_items",
        ["return_id"],
        schema="sales_agent",
    )