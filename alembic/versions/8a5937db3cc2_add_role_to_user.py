
"""add role to user

Revision ID: 8a5937db3cc2
Revises: 4b576ea6a44c
Create Date: 2026-11-21 08:47:49.940665

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# Revision identifiers
revision: str = "8a5937db3cc2"
down_revision: Union[str, Sequence[str], None] = "4b576ea6a44c"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Add role column to users table."""

    op.add_column(
        "users",
        sa.Column(
            "role",
            sa.Enum(
                "customer",
                "admin",
                name="role",
                native_enum=False,
                length=20,
            ),
            server_default="customer",
            nullable=False,
        ),
        schema="sales_agent",
    )


def downgrade() -> None:
    """Remove role column from users table."""

    op.drop_column(
        "users",
        "role",
        schema="sales_agent",
    )
