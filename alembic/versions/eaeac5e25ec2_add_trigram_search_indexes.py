"""add trigram search indexes

Revision ID: eaeac5e25ec2
Revises: d019fd8363f9
Create Date: 2026-12-02 17:22:21.700449
"""

from typing import Sequence, Union

from alembic import op


revision: str = "eaeac5e25ec2"
down_revision: Union[str, Sequence[str], None] = "d019fd8363f9"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS pg_trgm")

    op.execute("""
        CREATE INDEX IF NOT EXISTS ix_products_name_trgm
        ON products USING gin (name gin_trgm_ops)
    """)

    op.execute("""
        CREATE INDEX IF NOT EXISTS ix_products_description_trgm
        ON products USING gin (description gin_trgm_ops)
    """)

    op.execute("""
        CREATE INDEX IF NOT EXISTS ix_brands_name_trgm
        ON brands USING gin (name gin_trgm_ops)
    """)

    op.execute("""
        CREATE INDEX IF NOT EXISTS ix_categories_name_trgm
        ON categories USING gin (name gin_trgm_ops)
    """)


def downgrade() -> None:
    op.execute("DROP INDEX IF EXISTS ix_categories_name_trgm")
    op.execute("DROP INDEX IF EXISTS ix_brands_name_trgm")
    op.execute("DROP INDEX IF EXISTS ix_products_description_trgm")
    op.execute("DROP INDEX IF EXISTS ix_products_name_trgm")