
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.modules.returns.models import (
    ReturnItem,
    ReturnRequest,
    ReturnStatus,
)


class ReturnRepository:
    def __init__(self, db_session: AsyncSession):
        self.db_session = db_session

    async def create(
        self,
        return_request: ReturnRequest,
    ) -> ReturnRequest:
        self.db_session.add(return_request)
        await self.db_session.flush()
        await self.db_session.refresh(return_request)
        return return_request

    async def get_by_id(
        self,
        return_id: UUID,
    ) -> ReturnRequest | None:
        stmt = (
            select(ReturnRequest)
            .where(ReturnRequest.id == return_id)
            .options(selectinload(ReturnRequest.items))
        )
        return await self.db_session.scalar(stmt)

    async def get_by_id_for_update(
        self,
        return_id: UUID,
    ) -> ReturnRequest | None:
        stmt = (
            select(ReturnRequest)
            .where(ReturnRequest.id == return_id)
            .options(selectinload(ReturnRequest.items))
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        return await self.db_session.scalar(stmt)

    async def get_by_user(
        self,
        user_id: UUID,
        page: int = 1,
        page_size: int = 10,
    ) -> tuple[list[ReturnRequest], int]:
        base = select(ReturnRequest).where(
            ReturnRequest.user_id == user_id
        )

        total = await self.db_session.scalar(
            select(func.count()).select_from(
                base.with_only_columns(ReturnRequest.id).subquery()
            )
        )

        stmt = (
            base.options(selectinload(ReturnRequest.items))
            .order_by(ReturnRequest.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )

        result = await self.db_session.scalars(stmt)

        return list(result.all()), total or 0

    async def get_all(
        self,
        page: int = 1,
        page_size: int = 10,
    ) -> tuple[list[ReturnRequest], int]:
        stmt = (
            select(ReturnRequest)
            .options(selectinload(ReturnRequest.items))
            .order_by(ReturnRequest.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )

        count_stmt = select(func.count()).select_from(ReturnRequest)

        result = await self.db_session.scalars(stmt)
        total = await self.db_session.scalar(count_stmt)

        return list(result.all()), total or 0

    async def get_by_order_item(
        self,
        order_item_id: UUID,
        statuses: list[ReturnStatus],
    ) -> list[ReturnItem]:
        stmt = (
            select(ReturnItem)
            .join(ReturnRequest)
            .where(
                ReturnItem.order_item_id == order_item_id,
                ReturnRequest.status.in_(statuses),
            )
        )
        result = await self.db_session.scalars(stmt)
        return list(result.all())


    async def save(
        self,
        return_request: ReturnRequest,
    ) -> ReturnRequest:
        await self.db_session.flush()
        await self.db_session.refresh(return_request)

        return return_request
