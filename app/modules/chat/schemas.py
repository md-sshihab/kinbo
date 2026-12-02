
from pydantic import BaseModel, Field, field_validator

from app.integrations.llm.base import ChatMessage


class ChatRequest(BaseModel):
    content: str = Field(min_length=1, max_length=2000)

    @field_validator("content")
    @classmethod
    def validate_content(cls, value: str) -> str:
        value = value.strip()

        if not value:
            raise ValueError("Message cannot be empty or whitespace only")

        return value


class ChatResponse(BaseModel):
    reply: str


class ConversationRequest(BaseModel):
    content: str = Field(min_length=1, max_length=2000)
    history: list[ChatMessage] = Field(
        default_factory=list,
        max_length=20,
    )

    @field_validator("content")
    @classmethod
    def validate_content(cls, value: str) -> str:
        value = value.strip()

        if not value:
            raise ValueError("Message cannot be empty or whitespace only")

        return value


class AssistantResponse(BaseModel):
    reply: str
    tool_calls: list[str] = Field(default_factory=list)
