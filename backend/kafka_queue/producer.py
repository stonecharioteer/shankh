"""
Kafka notification producer for Shankha.
"""

import logging
from datetime import datetime, timedelta
from typing import Dict, Optional

from ..core.exceptions import KafkaError
from ..models import KafkaNotificationMessage, NotificationPriority
from .kafka_client import kafka_manager

logger = logging.getLogger(__name__)


class NotificationProducer:
    """Kafka producer for notifications."""

    def __init__(self) -> None:
        self.kafka_manager = kafka_manager

    async def send_notification(
        self,
        notification_id: str,
        device_id: str,
        title: str,
        message: str,
        priority: NotificationPriority = NotificationPriority.NORMAL,
        category: Optional[str] = None,
        action_url: Optional[str] = None,
        metadata: Optional[Dict[str, any]] = None,
        ttl_hours: Optional[int] = None,
    ) -> None:
        """Send notification to Kafka queue."""
        try:
            # Calculate expiration time
            expires_at = None
            if ttl_hours:
                expires_at = datetime.utcnow() + timedelta(hours=ttl_hours)

            # Create Kafka message
            kafka_message = KafkaNotificationMessage(
                notification_id=notification_id,
                device_id=device_id,
                title=title,
                message=message,
                priority=priority,
                category=category,
                action_url=action_url,
                metadata=metadata,
                created_at=datetime.utcnow(),
                expires_at=expires_at,
                delivery_attempts=0,
            )

            # Send to Kafka
            await self.kafka_manager.send_notification(
                kafka_message.model_dump(), device_id
            )

            logger.info(
                f"Notification queued for delivery: {notification_id} -> {device_id}"
            )

        except Exception as e:
            logger.error(f"Failed to queue notification {notification_id}: {e}")
            raise KafkaError(f"Failed to queue notification: {e}") from e

    async def send_priority_notification(
        self,
        notification_id: str,
        device_id: str,
        title: str,
        message: str,
        category: Optional[str] = None,
        action_url: Optional[str] = None,
        metadata: Optional[Dict[str, any]] = None,
    ) -> None:
        """Send high-priority notification that should be delivered immediately."""
        await self.send_notification(
            notification_id=notification_id,
            device_id=device_id,
            title=title,
            message=message,
            priority=NotificationPriority.HIGH,
            category=category,
            action_url=action_url,
            metadata=metadata,
            ttl_hours=24,  # High priority notifications expire in 24 hours
        )

    async def send_urgent_notification(
        self,
        notification_id: str,
        device_id: str,
        title: str,
        message: str,
        category: Optional[str] = None,
        action_url: Optional[str] = None,
        metadata: Optional[Dict[str, any]] = None,
    ) -> None:
        """Send urgent notification that must be delivered immediately."""
        await self.send_notification(
            notification_id=notification_id,
            device_id=device_id,
            title=title,
            message=message,
            priority=NotificationPriority.URGENT,
            category=category,
            action_url=action_url,
            metadata=metadata,
            ttl_hours=1,  # Urgent notifications expire in 1 hour
        )


# Global producer instance
notification_producer = NotificationProducer()