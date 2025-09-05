"""
Custom exception classes for Shankha backend.
"""

from typing import Any, Dict, Optional


class ShankhaException(Exception):
    """Base exception class for Shankha."""

    def __init__(
        self,
        message: str,
        error_code: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.error_code = error_code
        self.details = details or {}


class DatabaseError(ShankhaException):
    """Database operation error."""

    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None) -> None:
        super().__init__(message, "DATABASE_ERROR", details)


class KafkaError(ShankhaException):
    """Kafka operation error."""

    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None) -> None:
        super().__init__(message, "KAFKA_ERROR", details)


class DeviceNotFoundError(ShankhaException):
    """Device not found error."""

    def __init__(self, device_id: str) -> None:
        super().__init__(
            f"Device with ID '{device_id}' not found",
            "DEVICE_NOT_FOUND",
            {"device_id": device_id},
        )


class NotificationNotFoundError(ShankhaException):
    """Notification not found error."""

    def __init__(self, notification_id: str) -> None:
        super().__init__(
            f"Notification with ID '{notification_id}' not found",
            "NOTIFICATION_NOT_FOUND",
            {"notification_id": notification_id},
        )


class ValidationError(ShankhaException):
    """Validation error."""

    def __init__(self, message: str, field: Optional[str] = None) -> None:
        details = {"field": field} if field else {}
        super().__init__(message, "VALIDATION_ERROR", details)


class WebSocketError(ShankhaException):
    """WebSocket operation error."""

    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None) -> None:
        super().__init__(message, "WEBSOCKET_ERROR", details)