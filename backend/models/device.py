"""
Pydantic models for device operations.
"""

from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class DeviceStatus(str, Enum):
    """Device status enumeration."""

    ACTIVE = "active"
    INACTIVE = "inactive"
    SUSPENDED = "suspended"


class DeviceCreate(BaseModel):
    """Model for device registration."""

    name: str = Field(..., min_length=1, max_length=255, description="Device name")
    registration_token: str = Field(
        ..., min_length=10, max_length=512, description="Unique registration token"
    )
    os_version: Optional[str] = Field(None, max_length=50, description="Android OS version")
    app_version: Optional[str] = Field(None, max_length=20, description="Shankha app version")
    device_model: Optional[str] = Field(None, max_length=100, description="Device model")


class DeviceResponse(BaseModel):
    """Model for device API responses."""

    id: str
    name: str
    registration_token: str
    status: DeviceStatus
    created_at: datetime
    updated_at: datetime
    last_seen: Optional[datetime] = None
    os_version: Optional[str] = None
    app_version: Optional[str] = None
    device_model: Optional[str] = None

    class Config:
        from_attributes = True


class DeviceUpdate(BaseModel):
    """Model for updating device information."""

    name: Optional[str] = Field(None, min_length=1, max_length=255)
    status: Optional[DeviceStatus] = None
    os_version: Optional[str] = Field(None, max_length=50)
    app_version: Optional[str] = Field(None, max_length=20)
    device_model: Optional[str] = Field(None, max_length=100)


class DeviceList(BaseModel):
    """Model for device list responses."""

    devices: list[DeviceResponse]
    total: int
    page: int
    per_page: int
    has_next: bool
    has_prev: bool


class DeviceFilter(BaseModel):
    """Model for filtering devices."""

    status: Optional[DeviceStatus] = None
    name_contains: Optional[str] = None
    last_seen_after: Optional[datetime] = None
    last_seen_before: Optional[datetime] = None
    page: int = Field(default=1, ge=1)
    per_page: int = Field(default=50, ge=1, le=100)


class DeviceHeartbeat(BaseModel):
    """Model for device heartbeat/ping requests."""

    device_id: str
    timestamp: Optional[datetime] = Field(default_factory=datetime.utcnow)
    app_version: Optional[str] = Field(None, max_length=20)
    connection_type: Optional[str] = Field(None, description="wifi, mobile, etc.")


class DeviceStats(BaseModel):
    """Model for device statistics."""

    device_id: str
    total_notifications: int
    delivered_notifications: int
    acknowledged_notifications: int
    pending_notifications: int
    last_notification_at: Optional[datetime] = None
    delivery_success_rate: float = Field(..., ge=0.0, le=1.0)