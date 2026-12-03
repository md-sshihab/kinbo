
"""add knowledge full text search index

Revision ID: 9cc1f8e61f91
Revises: 1d5e2e538025
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op


revision: str = "9cc1f8e61f91"
down_revision: Union[str, Sequence[str], None] = "1d5e2e538025"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_index(
        "ix_knowledge_chunks_search_vector",
        "knowledge_chunks",
        [
            sa.literal_column(
                "to_tsvector('english', title || ' ' || content)"
            )
        ],
        schema="sales_agent",
        postgresql_using="gin",
    )


def downgrade() -> None:
    op.drop_index(
        "ix_knowledge_chunks_search_vector",
        table_name="knowledge_chunks",
        schema="sales_agent",
    )
