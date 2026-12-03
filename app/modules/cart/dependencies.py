from typing import Annotated

from fastapi import Depends

from app.db.session import SessionDep
from app.modules.bundles.repositories import ProductBundleRepository
from app.modules.cart.repositories import CartRepository
from app.modules.cart.services import CartService
from app.modules.catalog.repositories import ProductRepository
from app.modules.variants.repositories import ProductVariantRepository


def get_cart_service(session: SessionDep) -> CartService:
    return CartService(
        cart_repo=CartRepository(session),
        product_repo=ProductRepository(session),
        variant_repo=ProductVariantRepository(session),
        bundle_repo=ProductBundleRepository(session),
    )


CartServiceDep = Annotated[
    CartService,
    Depends(get_cart_service),
]
