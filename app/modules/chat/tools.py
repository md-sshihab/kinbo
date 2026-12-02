
import logging
from typing import Any, Literal

import httpx
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from app.core.exceptions.errors import NotFoundError
from app.integrations.llm.base import ToolSpec
from app.modules.catalog.schemas import ProductFilters, ProductRead
from app.modules.catalog.services import ProductService
from app.modules.knowledge.schemas import SearchMode, Source
from app.modules.knowledge.services import KnowledgeService


logger = logging.getLogger(__name__)


class ToolArgs(BaseModel):
    model_config = ConfigDict(extra="forbid")


class SearchProductsArgs(ToolArgs):
    query: str | None = Field(default=None, min_length=2, max_length=100)
    category: Literal["phone", "laptop", "tablet", "accessory"] | None = None
    max_price: float | None = Field(default=None, gt=0)


class GetProductDetailsArgs(ToolArgs):
    slug: str = Field(min_length=1)


class SearchPoliciesArgs(ToolArgs):
    query: str = Field(min_length=1, max_length=500)


SEARCH_PRODUCTS = ToolSpec(
    name="search_products",
    description=(
        "Search Kinbo's catalog. Returns up to 10 products with slug, name, "
        "price in BDT and stock availability. Call it before recommending products."
    ),
    parameters={
        "type": "object",
        "properties": {
            "query": {
                "type": "string",
                "minLength": 2,
                "maxLength": 100,
                "description": "A keyword from the product name, brand or description.",
            },
            "category": {
                "type": "string",
                "enum": ["phone", "laptop", "tablet", "accessory"],
            },
            "max_price": {
                "type": "number",
                "exclusiveMinimum": 0,
                "description": "The customer's maximum budget in BDT.",
            },
        },
        "additionalProperties": False,
    },
)

GET_PRODUCT_DETAILS = ToolSpec(
    name="get_product_details",
    description=(
        "Get full specifications, description, warranty and stock information "
        "for a product. Use a slug returned by search_products."
    ),
    parameters={
        "type": "object",
        "properties": {
            "slug": {"type": "string", "minLength": 1},
        },
        "required": ["slug"],
        "additionalProperties": False,
    },
)

SEARCH_POLICIES = ToolSpec(
    name="search_policies",
    description=(
        "Search Kinbo's policies about payment, EMI, delivery, order status, "
        "cancellation, returns, refunds, warranty and customer support."
    ),
    parameters={
        "type": "object",
        "properties": {
            "query": {
                "type": "string",
                "minLength": 1,
                "maxLength": 500,
                "description": "A short question in the customer's language.",
            },
        },
        "required": ["query"],
        "additionalProperties": False,
    },
)

TOOLS = [SEARCH_PRODUCTS, GET_PRODUCT_DETAILS, SEARCH_POLICIES]


def summary(product: ProductRead) -> dict[str, Any]:
    return {
        "slug": product.slug,
        "name": product.name,
        "price_bdt": str(product.price),
        "in_stock": product.in_stock,
    }


async def execute_tool(
    products: ProductService,
    knowledge: KnowledgeService,
    name: str,
    args: dict[str, Any],
) -> dict[str, Any]:

    try:
        if name == "search_products":
            validated = SearchProductsArgs.model_validate(args)

            filters = ProductFilters(
                q=validated.query,
                category=validated.category,
                max_price=validated.max_price,
                page_size=10,
            )

            page = await products.get_all_products(filters)

            return {
                "products": [summary(product) for product in page.items]
            }

        if name == "get_product_details":
            validated = GetProductDetailsArgs.model_validate(args)

            product = await products.get_product(validated.slug)

            return product.model_dump(mode="json", exclude={"id"})

        if name == "search_policies":
            validated = SearchPoliciesArgs.model_validate(args)

            hits = await knowledge.search(
                validated.query,
                SearchMode.HYBRID,
                Source.POLICY,
                limit=3,
            )

            return {
                "sections": [
                    {"title": hit.title, "text": hit.content}
                    for hit in hits
                ]
            }

        return {"error": f"Unknown tool: {name}"}

    except ValidationError:
        return {"error": "Invalid arguments supplied to the tool."}

    except NotFoundError:
        return {"error": "The requested product or information was not found."}

    except httpx.HTTPError:
        logger.exception("External service failed while executing tool: %s", name)
        return {"error": "An external service is temporarily unavailable."}

    except Exception:
        logger.exception("Unexpected error while executing tool: %s", name)
        return {"error": "The tool could not complete the request."}
