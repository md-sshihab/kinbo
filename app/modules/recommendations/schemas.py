from pydantic import BaseModel, Field

from app.modules.catalog.schemas import ProductRead


class RecommendationResponse(BaseModel):
    items: list[ProductRead]
    total: int


class RecommendationQuery(BaseModel):
    limit: int = Field(default=10, ge=1, le=50)
