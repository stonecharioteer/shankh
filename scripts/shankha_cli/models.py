"""
Data models for Shankha CLI.
"""

from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class NotificationPriority(str, Enum):
    """Notification priority levels."""

    LOW = "low"
    NORMAL = "normal"
    HIGH = "high"
    URGENT = "urgent"


class ShankhaService(BaseModel):
    """Discovered Shankha service information."""

    name: str
    addresses: List[str]
    port: int
    properties: Dict[str, str]
    server_name: str

    @property
    def version(self) -> Optional[str]:
        """Get service version from properties."""
        return self.properties.get("version")

    @property
    def api_version(self) -> Optional[str]:
        """Get API version from properties."""
        return self.properties.get("api_version")

    @property
    def primary_address(self) -> str:
        """Get the primary address for connecting."""
        # Backend now advertises the correct IP, so use it directly
        return self.addresses[0] if self.addresses else "localhost"
    
    @property  
    def discovered_address(self) -> str:
        """Get the discovered address (same as primary now).""" 
        return self.addresses[0] if self.addresses else "unknown"


class NotificationRequest(BaseModel):
    """Notification request model."""

    device_id: str
    title: str
    message: str
    priority: NotificationPriority = NotificationPriority.NORMAL
    category: Optional[str] = None
    action_url: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None
    ttl_hours: Optional[int] = None


class NotificationResponse(BaseModel):
    """Notification response model."""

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


class DeviceRegistration(BaseModel):
    """Device registration request."""

    name: str
    registration_token: str = Field(default_factory=lambda: f"cli-{datetime.now().timestamp()}")
    os_version: Optional[str] = "CLI"
    app_version: Optional[str] = "0.1.0"
    device_model: Optional[str] = "Shankha CLI"


class WebSocketMessage(BaseModel):
    """WebSocket message format."""

    type: str
    data: Optional[Dict[str, Any]] = None
    timestamp: Optional[str] = None
    message_id: Optional[str] = None


class APIResponse(BaseModel):
    """API response wrapper."""

    success: bool
    data: Optional[Any] = None
    message: Optional[str] = None
    error_code: Optional[str] = None