import uuid

from sqlalchemy import (
    DateTime,
    ForeignKey,
    Integer,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimeStampMixin
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.modules.catalog.models import Product


class RecentlyViewedProduct(Base, TimeStampMixin):
    __tablename__ = "recently_viewed_products"

    __table_args__ = (
        UniqueConstraint(
            "user_id",
            "product_id",
            name="uq_recently_viewed_user_product",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4,
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    product_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("products.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    viewed_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    view_count: Mapped[int] = mapped_column(
        Integer,
        default=1,
        server_default="1",
        nullable=False,
    )
    product: Mapped["Product"] = relationship(
        lazy="selectin",
    )
