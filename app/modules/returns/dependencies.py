from app.db.session import SessionDep
from app.modules.audit_logs.repositories import AuditLogRepository
from app.modules.catalog.repositories import ProductRepository
from app.modules.orders.repositories import OrderRepository
from app.modules.returns.repositories import ReturnRepository
from app.modules.returns.services import ReturnService


def get_return_service(session: SessionDep) -> ReturnService:
    return ReturnService(
        return_repo=ReturnRepository(session),
        order_repo=OrderRepository(session),
        product_repo=ProductRepository(session),
        audit_repo=AuditLogRepository(session),
    )
