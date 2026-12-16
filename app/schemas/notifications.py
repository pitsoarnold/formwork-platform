from datetime import datetime
from uuid import UUID

from pydantic import BaseModel

from app.schemas.projects import ReadModel


class NotificationRead(ReadModel):
    id: UUID
    user_id: UUID
    tenant_id: UUID
    project_id: UUID
    title: str
    message: str
    action_url: str
    is_read: bool
    created_at: datetime


class NotificationUpdate(BaseModel):
    is_read: bool = True
