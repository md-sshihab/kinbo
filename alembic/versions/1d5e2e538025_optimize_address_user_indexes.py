
"""optimize address user indexes

Revision ID: 1d5e2e538025
Revises: 9de4929f9f22
"""

from typing import Sequence, Union

from alembic import op


revision: str = "1d5e2e538025"
down_revision: Union[str, Sequence[str], None] = "9de4929f9f22"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.drop_index(
        "ix_addresses_user_id",
        table_name="addresses",
        schema="sales_agent",
    )

    op.create_index(
        "ix_addresses_user_default_created",
        "addresses",
        ["user_id", "is_default", "created_at"],
        schema="sales_agent",
        postgresql_ops={"is_default": "DESC", "created_at": "DESC"},
    )


def downgrade() -> None:
    op.drop_index(
        "ix_addresses_user_default_created",
        table_name="addresses",
        schema="sales_agent",
    )

    op.create_index(
        "ix_addresses_user_id",
        "addresses",
        ["user_id"],
        schema="sales_agent",
    )
