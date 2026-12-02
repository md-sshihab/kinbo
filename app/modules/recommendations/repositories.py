from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.catalog.models import Product
from app.modules.orders.models import Order, OrderItem, OrderStatus
from sqlalchemy.orm import selectinload


class RecommendationRepository:
    def __init__(self, session: AsyncSession):
        self.db_session = session

    async def get_similar_products(
        self,
        product_id: UUID,
        limit: int = 10,
    ) -> list[Product]:
        product = await self.db_session.get(
            Product,
            product_id,
        )

        if product is None or not product.is_active:
            return []

        stmt = (
            select(Product).options(
                selectinload(Product.images)
            )
            .where(
                Product.id != product_id,
                Product.category_id == product.category_id,
                Product.is_active.is_(True),
                Product.stock > 0,
            )
            .order_by(
                (Product.brand_id == product.brand_id).desc(),
                Product.created_at.desc(),
            )
            .limit(limit)
        )

        result = await self.db_session.scalars(stmt)

        return list(result.all())

    async def get_frequently_bought_together(
        self,
        product_id: UUID,
        limit: int = 10,
    ) -> list[Product]:
        purchased_together = (
            select(
                OrderItem.product_id,
                func.count(
                    func.distinct(OrderItem.order_id)
                ).label("purchase_count"),
            )
            .join(Order, Order.id == OrderItem.order_id)
            .where(
                OrderItem.order_id.in_(
                    select(OrderItem.order_id)
                    .join(
                        Order,
                        Order.id == OrderItem.order_id,
                    )
                    .where(
                        OrderItem.product_id == product_id,
                        Order.status == OrderStatus.DELIVERED,
                    )
                ),
                OrderItem.product_id != product_id,
                Order.status == OrderStatus.DELIVERED,
            )
            .group_by(OrderItem.product_id)
            .subquery()
        )


        stmt = (
            select(Product).options(
                selectinload(Product.images)
            )
            .join(
                purchased_together,
                Product.id == purchased_together.c.product_id,
            )
            .where(
                Product.is_active.is_(True),
                Product.stock > 0,
            )
            .order_by(
                purchased_together.c.purchase_count.desc()
            )
            .limit(limit)
        )

        result = await self.db_session.scalars(stmt)

        return list(result.all())

    async def get_popular_products(
        self,
        limit: int = 10,
    ) -> list[Product]:
        popular_products = (
            select(
                OrderItem.product_id.label("product_id"),
                func.sum(OrderItem.quantity).label("total_sold"),
            )
            .join(
                Order,
                Order.id == OrderItem.order_id,
            )
            .where(
                Order.status == OrderStatus.DELIVERED,
            )
            .group_by(OrderItem.product_id)
            .subquery()
        )

        stmt = (
            select(Product)
            .join(
                popular_products,
                Product.id == popular_products.c.product_id,
            )
            .options(selectinload(Product.images))
            .where(
                Product.is_active.is_(True),
                Product.stock > 0,
            )
            .order_by(
                popular_products.c.total_sold.desc()
            )
            .limit(limit)
        )

        result = await self.db_session.scalars(stmt)

        return list(result.all())
    async def get_personalized_products(
        self,
        user_id: UUID,
        limit: int = 10,
    ) -> list[Product]:
        purchased_categories = (
            select(Product.category_id)
            .join(
                OrderItem,
                Product.id == OrderItem.product_id,
            )
            .join(
                Order,
                Order.id == OrderItem.order_id,
            )
            .where(
                Order.user_id == user_id,
                Order.status == OrderStatus.DELIVERED,
            )
            .distinct()
        )

        purchased_products = (
            select(OrderItem.product_id)
            .join(
                Order,
                Order.id == OrderItem.order_id,
            )
            .where(
                Order.user_id == user_id,
                Order.status == OrderStatus.DELIVERED,
            )
        )

        stmt = (
            select(Product).options(
                selectinload(Product.images)
            )
            .where(
                Product.category_id.in_(purchased_categories),
                Product.id.notin_(purchased_products),
                Product.is_active.is_(True),
                Product.stock > 0,
            )
            .order_by(Product.created_at.desc())
            .limit(limit)
        )

        result = await self.db_session.scalars(stmt)

        return list(result.all())
