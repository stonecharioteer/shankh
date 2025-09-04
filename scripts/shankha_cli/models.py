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
        if not self.addresses:
            return "localhost"
        
        # Get the first address and resolve it for client connectivity
        discovered_ip = self.addresses[0]
        return self._resolve_client_address(discovered_ip)
    
    @property  
    def discovered_address(self) -> str:
        """Get the originally discovered address (for debugging)."""
        return self.addresses[0] if self.addresses else "unknown"
    
    def _resolve_client_address(self, ip: str) -> str:
        """Resolve the best IP address for clients to connect to."""
        # Docker container IPs (typically 172.x.x.x) should be localhost for external clients
        if ip.startswith("172."):
            return "127.0.0.1"
        
        # Docker default bridge network
        if ip.startswith("172.17."):
            return "127.0.0.1"
            
        # Common local network ranges are fine to use directly
        if (ip.startswith("192.168.") or 
            ip.startswith("10.") or 
            ip.startswith("169.254.") or
            ip == "127.0.0.1"):
            return ip
            
        # For any other IP, assume localhost is safer
        return "127.0.0.1"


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