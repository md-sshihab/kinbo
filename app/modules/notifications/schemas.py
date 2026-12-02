
from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.modules.notifications.models import NotificationType


class NotificationCreate(BaseModel):
    user_id: UUID
    notification_type: NotificationType
    title: str = Field(min_length=1, max_length=200)
    message: str = Field(min_length=1)


class NotificationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID
    notification_type: NotificationType
    title: str
    message: str
    is_read: bool
    read_at: datetime | None
    created_at: datetime
    updated_at: datetime


class NotificationList(BaseModel):
    items: list[NotificationRead]
    total: int
    unread_count: int


class NotificationMarkRead(BaseModel):
    notification_ids: list[UUID] = Field(min_length=1)
