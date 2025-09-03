"""
Queue module for Kafka-based notification handling.
"""

from .kafka_client import KafkaManager, init_kafka, kafka_manager
from .producer import NotificationProducer, notification_producer

__all__ = [
    "KafkaManager",
    "kafka_manager",
    "init_kafka",
    "NotificationProducer", 
    "notification_producer",
]