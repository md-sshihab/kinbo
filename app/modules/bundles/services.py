from decimal import Decimal, ROUND_HALF_UP
from uuid import UUID

from fastapi import HTTPException, status

from app.modules.bundles.models import (
    BundleDiscountType,
    BundleItem,
    ProductBundle,
)
from app.modules.bundles.repositories import ProductBundleRepository
from app.modules.bundles.schemas import (
    ProductBundleCreate,
    ProductBundleUpdate,
)
from app.modules.catalog.repositories import ProductRepository
from app.modules.catalog.services import ProductService


class ProductBundleService:
    def __init__(
        self,
        bundle_repo: ProductBundleRepository,
        product_repo: ProductRepository,
        product_service: ProductService,
    ) -> None:
        self.bundle_repo = bundle_repo
        self.product_repo = product_repo
        self.product_service = product_service

    @staticmethod
    def _money(value: Decimal) -> Decimal:
        return value.quantize(
            Decimal("0.01"),
            rounding=ROUND_HALF_UP,
        )

    async def create_bundle(
        self,
        data: ProductBundleCreate,
    ) -> ProductBundle:
        if len(data.items) < 2:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="A bundle must contain at least 2 products.",
            )

        bundle_items = []

        for item in data.items:
            product = await self.product_repo.get_by_id(
                item.product_id
            )

            if product is None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Product {item.product_id} not found.",
                )

            if product.stock < item.quantity:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Insufficient stock for {product.name}.",
                )

            bundle_items.append(
                BundleItem(
                    product_id=product.id,
                    quantity=item.quantity,
                )
            )

        bundle = ProductBundle(
            name=data.name,
            description=data.description,
            discount_type=data.discount_type,
            discount_value=data.discount_value,
            items=bundle_items,
        )

        return await self.bundle_repo.create(bundle)

    async def _build_response(
        self,
        bundle: ProductBundle,
    ) -> dict:
        subtotal = sum(
            (
                item.product.price * item.quantity
                for item in bundle.items
            ),
            Decimal("0.00"),
        )

        if bundle.discount_type == BundleDiscountType.PERCENTAGE:
            discount = (
                subtotal
                * bundle.discount_value
                / Decimal("100")
            )
        else:
            discount = bundle.discount_value

        discount = min(discount, subtotal)
        discount = self._money(discount)

        final_price = self._money(subtotal - discount)

        product_reads = {}

        for item in bundle.items:
            product_reads[item.product_id] = (
                await self.product_service._to_read(
                    item.product
                )
            )

        return {
            "id": bundle.id,
            "name": bundle.name,
            "description": bundle.description,
            "discount_type": bundle.discount_type,
            "discount_value": bundle.discount_value,
            "is_active": bundle.is_active,
            "items": [
                {
                    "id": item.id,
                    "product_id": item.product_id,
                    "quantity": item.quantity,
                    "product": product_reads[item.product_id],
                }
                for item in bundle.items
            ],
            "subtotal": self._money(subtotal),
            "discount_amount": discount,
            "final_price": final_price,
        }

    async def get_bundle(
        self,
        bundle_id: UUID,
        active_only: bool = True,
    ):
        bundle = await self.bundle_repo.get_by_id(bundle_id)

        if bundle is None or (active_only and not bundle.is_active):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Bundle not found.",
            )

        return await self._build_response(bundle)

    async def get_bundles(
        self,
        page: int = 1,
        page_size: int = 20,
        active_only: bool = True,
    ):
        bundles, total = await self.bundle_repo.get_all(
            page=page,
            page_size=page_size,
            active_only=active_only,
        )

        return {
            "items": [
                await self._build_response(bundle)
                for bundle in bundles
            ],
            "total": total,
        }

    async def update_bundle(
        self,
        bundle_id: UUID,
        data: ProductBundleUpdate,
    ) -> ProductBundle:
        bundle = await self.bundle_repo.get_by_id(bundle_id)

        if bundle is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Bundle not found.",
            )

        update_data = data.model_dump(exclude_unset=True)

        discount_value = update_data.get("discount_value")

        if (
            discount_value is not None
            and bundle.discount_type == BundleDiscountType.PERCENTAGE
            and discount_value > 100
        ):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Percentage discount cannot exceed 100.",
            )

        for field, value in update_data.items():
            setattr(bundle, field, value)

        return await self.bundle_repo.save(bundle)

    async def delete_bundle(
        self,
        bundle_id: UUID,
    ) -> None:
        bundle = await self.bundle_repo.get_by_id(bundle_id)

        if bundle is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Bundle not found.",
            )

        await self.bundle_repo.delete(bundle)
