"""
Pydantic models for Shankha backend API.
"""

from .device import (
    DeviceCreate,
    DeviceFilter,
    DeviceHeartbeat,
    DeviceList,
    DeviceResponse,
    DeviceStats,
    DeviceStatus,
    DeviceUpdate,
)
from .notification import (
    KafkaNotificationMessage,
    NotificationCreate,
    NotificationFilter,
    NotificationList,
    NotificationPriority,
    NotificationResponse,
    NotificationUpdate,
)
from .response import (
    APIResponse,
    ErrorResponse,
    HealthCheckResponse,
    PaginationMetadata,
    SuccessResponse,
    WebSocketAckMessage,
    WebSocketErrorMessage,
    WebSocketHeartbeatMessage,
    WebSocketMessage,
    WebSocketNotificationMessage,
)

__all__ = [
    # Device models
    "DeviceCreate",
    "DeviceResponse",
    "DeviceUpdate",
    "DeviceList",
    "DeviceFilter",
    "DeviceHeartbeat",
    "DeviceStats",
    "DeviceStatus",
    # Notification models
    "NotificationCreate",
    "NotificationResponse",
    "NotificationUpdate",
    "NotificationList",
    "NotificationFilter",
    "NotificationPriority",
    "KafkaNotificationMessage",
    # Response models
    "APIResponse",
    "ErrorResponse",
    "SuccessResponse",
    "HealthCheckResponse",
    "PaginationMetadata",
    "WebSocketMessage",
    "WebSocketNotificationMessage",
    "WebSocketHeartbeatMessage",
    "WebSocketAckMessage",
    "WebSocketErrorMessage",
]