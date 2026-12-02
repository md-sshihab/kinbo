
import enum
import uuid
from decimal import Decimal

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Enum,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimeStampMixin
from app.modules.catalog.models import Product


class BundleDiscountType(str, enum.Enum):
    PERCENTAGE = "percentage"
    FIXED = "fixed"


class ProductBundle(Base, TimeStampMixin):
    __tablename__ = "product_bundles"

    __table_args__ = (
        CheckConstraint(
            "discount_value >= 0",
            name="bundle_discount_value_non_negative",
        ),
        CheckConstraint(
            "discount_type != 'percentage' OR discount_value <= 100",
            name="bundle_percentage_discount_max_100",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4,
    )

    name: Mapped[str] = mapped_column(
        String(150),
        nullable=False,
    )

    description: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    discount_type: Mapped[BundleDiscountType] = mapped_column(
        Enum(
            BundleDiscountType,
            native_enum=False,
            length=20,
            values_callable=lambda e: [m.value for m in e],
        ),
        nullable=False,
    )

    discount_value: Mapped[Decimal] = mapped_column(
        Numeric(10, 2),
        default=Decimal("0.00"),
        nullable=False,
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
    )

    items: Mapped[list["BundleItem"]] = relationship(
        back_populates="bundle",
        cascade="all, delete-orphan",
        lazy="selectin",
    )


class BundleItem(Base, TimeStampMixin):
    __tablename__ = "bundle_items"

    __table_args__ = (
        UniqueConstraint(
            "bundle_id",
            "product_id",
            name="uq_bundle_item_product",
        ),
        CheckConstraint(
            "quantity > 0",
            name="bundle_item_quantity_positive",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4,
    )

    bundle_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("product_bundles.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    product_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("products.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )

    quantity: Mapped[int] = mapped_column(
        Integer,
        default=1,
        nullable=False,
    )

    bundle: Mapped["ProductBundle"] = relationship(
        back_populates="items",
    )

    product: Mapped["Product"] = relationship(
        lazy="selectin",
    )
