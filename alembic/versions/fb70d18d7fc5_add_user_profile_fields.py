
"""add user profile fields

Revision ID: fb70d18d7fc5
Revises: 23f4290a6ae1
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "fb70d18d7fc5"
down_revision: Union[str, Sequence[str], None] = "23f4290a6ae1"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Add nullable columns first for existing users.
    op.add_column(
        "users",
        sa.Column("full_name", sa.String(length=255), nullable=True),
    )

    op.add_column(
        "users",
        sa.Column("phone", sa.String(length=20), nullable=True),
    )

    # Provide placeholder values for existing users.
    op.execute(
        "UPDATE users SET full_name = 'Existing User' "
        "WHERE full_name IS NULL"
    )

    op.execute(
        "UPDATE users SET phone = '0000000000' "
        "WHERE phone IS NULL"
    )

    # Make both columns mandatory.
    op.alter_column(
        "users",
        "full_name",
        existing_type=sa.String(length=255),
        nullable=False,
    )

    op.alter_column(
        "users",
        "phone",
        existing_type=sa.String(length=20),
        nullable=False,
    )

    op.create_index(
        op.f("ix_users_phone"),
        "users",
        ["phone"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(
        op.f("ix_users_phone"),
        table_name="users",
    )

    op.drop_column("users", "phone")
    op.drop_column("users", "full_name")
