
from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.modules.questions.models import QuestionStatus


class ProductQuestionCreate(BaseModel):
    question: str = Field(min_length=5, max_length=3000)


class ProductQuestionAnswer(BaseModel):
    answer: str = Field(min_length=1, max_length=5000)


class ProductQuestionStatusUpdate(BaseModel):
    status: QuestionStatus


class ProductQuestionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID
    product_id: UUID
    question: str
    answer: str | None
    answered_by: UUID | None
    status: QuestionStatus
    created_at: datetime
    updated_at: datetime


class ProductQuestionList(BaseModel):
    items: list[ProductQuestionRead]
    total: int
    page: int
    page_size: int
