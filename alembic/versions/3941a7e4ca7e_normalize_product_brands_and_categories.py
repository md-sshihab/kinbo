"""normalize product brands and categories

Revision ID: 3941a7e4ca7e
Revises: cd5676f6f9ed
"""

import re
import uuid
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op


revision: str = "3941a7e4ca7e"
down_revision: Union[str, Sequence[str], None] = "cd5676f6f9ed"
branch_labels = None
depends_on = None


def make_slug(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    return slug or str(uuid.uuid4())

def unique_slug(value: str, used_slugs: set[str]) -> str:
    base_slug = make_slug(value)
    slug = base_slug
    counter = 1

    while slug in used_slugs:
        slug = f"{base_slug}-{counter}"
        counter += 1

    used_slugs.add(slug)
    return slug


def upgrade() -> None:
    op.create_table(
        "brands",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("slug", sa.String(120), nullable=False),
        sa.Column("description", sa.Text(), server_default="", nullable=False),
        sa.Column("is_active", sa.Boolean(), server_default="true", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("name"),
    )
    op.create_index("ix_brands_slug", "brands", ["slug"], unique=True)

    op.create_table(
        "categories",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("slug", sa.String(120), nullable=False),
        sa.Column("description", sa.Text(), server_default="", nullable=False),
        sa.Column("is_active", sa.Boolean(), server_default="true", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("name"),
    )
    op.create_index("ix_categories_slug", "categories", ["slug"], unique=True)

    op.add_column("products", sa.Column("brand_id", sa.Uuid(), nullable=True))
    op.add_column("products", sa.Column("category_id", sa.Uuid(), nullable=True))

    connection = op.get_bind()

    brands_table = sa.table(
        "brands",
        sa.column("id", sa.Uuid()),
        sa.column("name", sa.String()),
        sa.column("slug", sa.String()),
    )

    categories_table = sa.table(
        "categories",
        sa.column("id", sa.Uuid()),
        sa.column("name", sa.String()),
        sa.column("slug", sa.String()),
    )

    old_brands = connection.execute(
        sa.text("SELECT DISTINCT brand FROM products ORDER BY brand")
    ).scalars().all()

    used_brand_slugs: set[str] = set()

    brand_rows = [
        {
            "id": uuid.uuid4(),
            "name": name,
            "slug": unique_slug(name, used_brand_slugs),
        }
        for name in old_brands
    ]

    if brand_rows:
        connection.execute(sa.insert(brands_table), brand_rows)

    old_categories = connection.execute(
        sa.text("SELECT DISTINCT category FROM products ORDER BY category")
    ).scalars().all()

    used_category_slugs: set[str] = set()

    category_rows = [
        {
            "id": uuid.uuid4(),
            "name": name,
            "slug": unique_slug(name, used_category_slugs),
        }
        for name in old_categories
    ]

    if category_rows:
        connection.execute(sa.insert(categories_table), category_rows)

    connection.execute(
        sa.text("""
            UPDATE products AS p
            SET brand_id = b.id
            FROM brands AS b
            WHERE lower(b.name) = lower(p.brand)
        """)
    )

    connection.execute(
        sa.text("""
            UPDATE products AS p
            SET category_id = c.id
            FROM categories AS c
            WHERE lower(c.name) = lower(p.category)
        """)
    )

    op.alter_column("products", "brand_id", nullable=False)
    op.alter_column("products", "category_id", nullable=False)

    op.drop_index("ix_products_brand", table_name="products")
    op.drop_index("ix_products_category", table_name="products")

    op.create_index("ix_products_brand_id", "products", ["brand_id"])
    op.create_index("ix_products_category_id", "products", ["category_id"])

    op.create_foreign_key(
        "fk_products_brand_id_brands",
        "products",
        "brands",
        ["brand_id"],
        ["id"],
        ondelete="RESTRICT",
    )

    op.create_foreign_key(
        "fk_products_category_id_categories",
        "products",
        "categories",
        ["category_id"],
        ["id"],
        ondelete="RESTRICT",
    )

    op.drop_column("products", "brand")
    op.drop_column("products", "category")


def downgrade() -> None:
    op.add_column(
        "products",
        sa.Column("brand", sa.String(255), nullable=True),
    )
    op.add_column(
        "products",
        sa.Column("category", sa.String(20), nullable=True),
    )

    connection = op.get_bind()

    connection.execute(
        sa.text("""
            UPDATE products AS p
            SET brand = b.name
            FROM brands AS b
            WHERE p.brand_id = b.id
        """)
    )

    connection.execute(
        sa.text("""
            UPDATE products AS p
            SET category = c.name
            FROM categories AS c
            WHERE p.category_id = c.id
        """)
    )

    op.alter_column("products", "brand", nullable=False)
    op.alter_column("products", "category", nullable=False)

    op.drop_constraint(
        "fk_products_brand_id_brands",
        "products",
        type_="foreignkey",
    )
    op.drop_constraint(
        "fk_products_category_id_categories",
        "products",
        type_="foreignkey",
    )

    op.drop_index("ix_products_brand_id", table_name="products")
    op.drop_index("ix_products_category_id", table_name="products")

    op.create_index("ix_products_brand", "products", ["brand"])
    op.create_index("ix_products_category", "products", ["category"])

    op.drop_column("products", "brand_id")
    op.drop_column("products", "category_id")

    op.drop_index("ix_categories_slug", table_name="categories")
    op.drop_table("categories")

    op.drop_index("ix_brands_slug", table_name="brands")
    op.drop_table("brands")
