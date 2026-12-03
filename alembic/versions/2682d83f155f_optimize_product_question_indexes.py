"""optimize product question indexes

Revision ID: 2682d83f155f
Revises: a30f464a572c
"""

from typing import Sequence, Union

from alembic import op


revision: str = "2682d83f155f"
down_revision: Union[str, Sequence[str], None] = "a30f464a572c"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.drop_index(
        "ix_product_questions_product_id",
        table_name="product_questions",
        schema="sales_agent",
    )
    op.drop_index(
        "ix_product_questions_product_status",
        table_name="product_questions",
        schema="sales_agent",
    )
    op.drop_index(
        "ix_product_questions_user_id",
        table_name="product_questions",
        schema="sales_agent",
    )
    op.drop_index(
        "ix_product_questions_status",
        table_name="product_questions",
        schema="sales_agent",
    )

    op.create_index(
        "ix_product_questions_product_status_created",
        "product_questions",
        ["product_id", "status", "created_at"],
        schema="sales_agent",
        postgresql_ops={"created_at": "DESC"},
    )
    op.create_index(
        "ix_product_questions_user_created",
        "product_questions",
        ["user_id", "created_at"],
        schema="sales_agent",
        postgresql_ops={"created_at": "DESC"},
    )
    op.create_index(
        "ix_product_questions_status_created",
        "product_questions",
        ["status", "created_at"],
        schema="sales_agent",
        postgresql_ops={"created_at": "DESC"},
    )
    op.create_index(
        "ix_product_questions_created_at",
        "product_questions",
        ["created_at"],
        schema="sales_agent",
        postgresql_ops={"created_at": "DESC"},
    )


def downgrade() -> None:
    op.drop_index(
        "ix_product_questions_created_at",
        table_name="product_questions",
        schema="sales_agent",
    )
    op.drop_index(
        "ix_product_questions_status_created",
        table_name="product_questions",
        schema="sales_agent",
    )
    op.drop_index(
        "ix_product_questions_user_created",
        table_name="product_questions",
        schema="sales_agent",
    )
    op.drop_index(
        "ix_product_questions_product_status_created",
        table_name="product_questions",
        schema="sales_agent",
    )

    op.create_index(
        "ix_product_questions_product_id",
        "product_questions",
        ["product_id"],
        schema="sales_agent",
    )
    op.create_index(
        "ix_product_questions_product_status",
        "product_questions",
        ["product_id", "status"],
        schema="sales_agent",
    )
    op.create_index(
        "ix_product_questions_user_id",
        "product_questions",
        ["user_id"],
        schema="sales_agent",
    )
    op.create_index(
        "ix_product_questions_status",
        "product_questions",
        ["status"],
        schema="sales_agent",
    )