"""
Common response models for Shankha API.
"""

from typing import Any, Dict, Generic, Optional, TypeVar

from pydantic import BaseModel

T = TypeVar("T")


class APIResponse(BaseModel, Generic[T]):
    """Generic API response wrapper."""

    success: bool
    data: Optional[T] = None
    message: Optional[str] = None
    error_code: Optional[str] = None
    details: Optional[Dict[str, Any]] = None


class ErrorResponse(BaseModel):
    """Error response model."""

    success: bool = False
    message: str
    error_code: Optional[str] = None
    details: Optional[Dict[str, Any]] = None


class SuccessResponse(BaseModel):
    """Success response model."""

    success: bool = True
    message: str
    data: Optional[Dict[str, Any]] = None


class HealthCheckResponse(BaseModel):
    """Health check response model."""

    status: str
    version: str
    timestamp: str
    services: Dict[str, str]  # service_name -> status


class PaginationMetadata(BaseModel):
    """Pagination metadata for list responses."""

    page: int
    per_page: int
    total: int
    pages: int
    has_next: bool
    has_prev: bool


class WebSocketMessage(BaseModel):
    """WebSocket message format."""

    type: str  # "notification", "heartbeat", "ack", "error"
    data: Optional[Dict[str, Any]] = None
    timestamp: Optional[str] = None
    message_id: Optional[str] = None


class WebSocketNotificationMessage(WebSocketMessage):
    """WebSocket notification message."""

    type: str = "notification"
    notification_id: str
    title: str
    message: str
    priority: str
    category: Optional[str] = None
    action_url: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None
    created_at: str


class WebSocketHeartbeatMessage(WebSocketMessage):
    """WebSocket heartbeat message."""

    type: str = "heartbeat"
    server_time: str


class WebSocketAckMessage(WebSocketMessage):
    """WebSocket acknowledgment message."""

    type: str = "ack"
    notification_id: str
    acknowledged_at: str


class WebSocketErrorMessage(WebSocketMessage):
    """WebSocket error message."""

    type: str = "error"
    error_code: str
    error_message: str