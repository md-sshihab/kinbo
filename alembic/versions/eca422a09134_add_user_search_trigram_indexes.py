"""add user search trigram indexes

Revision ID: eca422a09134
Revises: eaeac5e25ec2
Create Date: 2026-12-02 17:24:49.189751
"""

from typing import Sequence, Union

from alembic import op


revision: str = "eca422a09134"
down_revision: Union[str, Sequence[str], None] = "eaeac5e25ec2"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("""
        CREATE INDEX IF NOT EXISTS ix_users_full_name_trgm
        ON users USING gin (full_name gin_trgm_ops)
    """)

    op.execute("""
        CREATE INDEX IF NOT EXISTS ix_users_email_trgm
        ON users USING gin (email gin_trgm_ops)
    """)

    op.execute("""
        CREATE INDEX IF NOT EXISTS ix_users_phone_trgm
        ON users USING gin (phone gin_trgm_ops)
    """)


def downgrade() -> None:
    op.execute("DROP INDEX IF EXISTS ix_users_phone_trgm")
    op.execute("DROP INDEX IF EXISTS ix_users_email_trgm")
    op.execute("DROP INDEX IF EXISTS ix_users_full_name_trgm")