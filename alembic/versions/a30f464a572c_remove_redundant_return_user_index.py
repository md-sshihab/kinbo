"""remove redundant return user index

Revision ID: a30f464a572c
Revises: 38f1a6a43290
"""

from typing import Sequence, Union

from alembic import op


revision: str = "a30f464a572c"
down_revision: Union[str, Sequence[str], None] = "38f1a6a43290"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.drop_index(
        "ix_returns_user_id",
        table_name="returns",
        schema="sales_agent",
    )


def downgrade() -> None:
    op.create_index(
        "ix_returns_user_id",
        "returns",
        ["user_id"],
        schema="sales_agent",
    )