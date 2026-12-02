import uuid
from decimal import Decimal

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    ForeignKey,
    Numeric,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimeStampMixin


class ShippingZone(Base, TimeStampMixin):
    __tablename__ = "shipping_zones"

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4,
    )

    name: Mapped[str] = mapped_column(
        String(100),
        unique=True,
        nullable=False,
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        server_default="true",
        nullable=False,
    )

    areas: Mapped[list["ShippingArea"]] = relationship(
        back_populates="zone",
        cascade="all, delete-orphan",
        lazy="selectin",
    )

    rate: Mapped["ShippingRate | None"] = relationship(
        back_populates="zone",
        cascade="all, delete-orphan",
        uselist=False,
        lazy="selectin",
    )


class ShippingArea(Base, TimeStampMixin):
    __tablename__ = "shipping_areas"

    __table_args__ = (
        UniqueConstraint(
            "name",
            name="uq_shipping_area_name",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4,
    )

    zone_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("shipping_zones.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    name: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )

    zone: Mapped["ShippingZone"] = relationship(
        back_populates="areas",
    )


class ShippingRate(Base, TimeStampMixin):
    __tablename__ = "shipping_rates"

    __table_args__ = (
        UniqueConstraint(
            "zone_id",
            name="uq_shipping_rate_zone",
        ),
        CheckConstraint(
            "shipping_fee >= 0",
            name="shipping_fee_non_negative",
        ),
        CheckConstraint(
            "free_shipping_threshold IS NULL OR free_shipping_threshold >= 0",
            name="free_shipping_threshold_non_negative",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4,
    )

    zone_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("shipping_zones.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    shipping_fee: Mapped[Decimal] = mapped_column(
        Numeric(10, 2),
        nullable=False,
    )

    free_shipping_threshold: Mapped[Decimal | None] = mapped_column(
        Numeric(12, 2),
        nullable=True,
    )

    zone: Mapped["ShippingZone"] = relationship(
        back_populates="rate",
    )
