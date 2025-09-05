"""
Pydantic models for notification operations.
"""

import json
from datetime import datetime
from enum import Enum
from typing import Any, Dict, Optional

from pydantic import BaseModel, Field, field_validator


class NotificationPriority(str, Enum):
    """Notification priority levels."""

    LOW = "low"
    NORMAL = "normal"
    HIGH = "high"
    URGENT = "urgent"


class NotificationCreate(BaseModel):
    """Model for creating a new notification."""

    device_id: str = Field(..., description="Target device ID")
    title: str = Field(..., min_length=1, max_length=255, description="Notification title")
    message: str = Field(..., min_length=1, description="Notification message content")
    priority: NotificationPriority = Field(
        default=NotificationPriority.NORMAL, description="Notification priority"
    )
    category: Optional[str] = Field(None, max_length=50, description="Notification category")
    action_url: Optional[str] = Field(None, max_length=512, description="Action URL")
    metadata: Optional[Dict[str, Any]] = Field(None, description="Additional metadata")
    ttl_hours: Optional[int] = Field(
        None, ge=1, le=168, description="Time-to-live in hours (max 7 days)"
    )

    @field_validator("metadata")
    @classmethod
    def validate_metadata(cls, v: Optional[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
        """Validate metadata can be JSON serialized."""
        if v is not None:
            try:
                json.dumps(v)
            except (TypeError, ValueError) as e:
                raise ValueError("Metadata must be JSON serializable") from e
        return v


class NotificationResponse(BaseModel):
    """Model for notification API responses."""

    id: str
    device_id: str
    title: str
    message: str
    priority: NotificationPriority
    category: Optional[str] = None
    action_url: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None
    created_at: datetime
    delivered_at: Optional[datetime] = None
    acknowledged_at: Optional[datetime] = None
    expires_at: Optional[datetime] = None
    is_delivered: bool = False
    is_acknowledged: bool = False
    delivery_attempts: int = 0

    class Config:
        from_attributes = True


class NotificationUpdate(BaseModel):
    """Model for updating notification status."""

    is_delivered: Optional[bool] = None
    is_acknowledged: Optional[bool] = None
    delivered_at: Optional[datetime] = None
    acknowledged_at: Optional[datetime] = None


class NotificationList(BaseModel):
    """Model for notification list responses."""

    notifications: list[NotificationResponse]
    total: int
    page: int
    per_page: int
    has_next: bool
    has_prev: bool


class NotificationFilter(BaseModel):
    """Model for filtering notifications."""

    device_id: Optional[str] = None
    priority: Optional[NotificationPriority] = None
    category: Optional[str] = None
    is_delivered: Optional[bool] = None
    is_acknowledged: Optional[bool] = None
    created_after: Optional[datetime] = None
    created_before: Optional[datetime] = None
    page: int = Field(default=1, ge=1)
    per_page: int = Field(default=50, ge=1, le=100)


class KafkaNotificationMessage(BaseModel):
    """Model for Kafka notification messages."""

    notification_id: str
    device_id: str
    title: str
    message: str
    priority: NotificationPriority
    category: Optional[str] = None
    action_url: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None
    created_at: datetime
    expires_at: Optional[datetime] = None
    delivery_attempts: int = 0
    retry_after: Optional[datetime] = None

    class Config:
        json_encoders = {datetime: lambda v: v.isoformat()}