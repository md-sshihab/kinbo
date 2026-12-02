
import uuid
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.modules.catalog.models import Product
    from app.modules.variants.models import ProductVariant
    from app.modules.bundles.models import ProductBundle
from sqlalchemy import (
    CheckConstraint,
    ForeignKey,
    Integer,
    UniqueConstraint,
)

from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimeStampMixin


class Cart(Base, TimeStampMixin):
    __tablename__ = "carts"

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4,
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
        index=True,
    )

    items: Mapped[list["CartItem"]] = relationship(
        back_populates="cart",
        cascade="all, delete-orphan",
        lazy="selectin",
    )


class CartItem(Base, TimeStampMixin):
    __tablename__ = "cart_items"

    __table_args__ = (
        UniqueConstraint(
            "cart_id",
            "product_id",
            "variant_id",
            "bundle_id",
            name="uq_cart_item_cart_product_variant_bundle",
            postgresql_nulls_not_distinct=True,
        ),
        CheckConstraint(
            "quantity > 0",
            name="cart_item_quantity_positive",
        ),
        CheckConstraint(
            """
            (
                product_id IS NOT NULL
                AND bundle_id IS NULL
            )
            OR
            (
                product_id IS NULL
                AND bundle_id IS NOT NULL
                AND variant_id IS NULL
            )
            """,
            name="cart_item_product_or_bundle_required",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4,
    )

    cart_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("carts.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    product_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("products.id", ondelete="RESTRICT"),
        nullable=True,
        index=True,
    )

    variant_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("product_variants.id", ondelete="RESTRICT"),
        nullable=True,
        index=True,
    )
    bundle_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("product_bundles.id", ondelete="RESTRICT"),
        nullable=True,
        index=True,
    )

    quantity: Mapped[int] = mapped_column(
        Integer,
        default=1,
        server_default="1",
        nullable=False,
    )

    cart: Mapped["Cart"] = relationship(
        back_populates="items",
    )

    product: Mapped["Product"] = relationship(
        "Product",
        lazy="joined",
    )

    variant: Mapped["ProductVariant | None"] = relationship(
        "ProductVariant",
        lazy="joined",
    )

    bundle: Mapped["ProductBundle | None"] = relationship(
        "ProductBundle",
        lazy="joined",
    )
