"""
Kafka client for Shankha notification system.
Modern Kafka without Zookeeper (KRaft mode).
"""

import asyncio
import json
import logging
from typing import Any, AsyncGenerator, Dict, List, Optional

from aiokafka import AIOKafkaConsumer, AIOKafkaProducer
from aiokafka.errors import KafkaError as AIOKafkaError
from kafka import KafkaProducer
from kafka.admin import ConfigResource, ConfigResourceType, KafkaAdminClient, NewTopic
from kafka.errors import KafkaError as SyncKafkaError, TopicAlreadyExistsError

from ..core.config import settings
from ..core.exceptions import KafkaError

logger = logging.getLogger(__name__)


class KafkaManager:
    """Kafka connection and operations manager."""

    def __init__(
        self,
        bootstrap_servers: str = settings.kafka_bootstrap_servers,
        topic: str = settings.kafka_topic,
        group_id: str = settings.kafka_group_id,
    ) -> None:
        self.bootstrap_servers = bootstrap_servers
        self.topic = topic
        self.group_id = group_id
        self._producer: Optional[AIOKafkaProducer] = None
        self._consumer: Optional[AIOKafkaConsumer] = None
        self._admin_client: Optional[KafkaAdminClient] = None

    async def start_producer(self) -> None:
        """Start Kafka producer."""
        if self._producer is None:
            try:
                self._producer = AIOKafkaProducer(
                    bootstrap_servers=self.bootstrap_servers,
                    value_serializer=lambda v: json.dumps(v).encode("utf-8"),
                    key_serializer=lambda k: k.encode("utf-8") if k else None,
                    # Modern Kafka settings
                    acks="all",  # Wait for all replicas to acknowledge
                    retries=3,
                    enable_idempotence=True,  # Ensure exactly-once semantics
                    max_in_flight_requests_per_connection=1,  # For ordering
                )
                await self._producer.start()
                logger.info("Kafka producer started")
            except AIOKafkaError as e:
                raise KafkaError(f"Failed to start Kafka producer: {e}") from e

    async def start_consumer(self) -> None:
        """Start Kafka consumer."""
        if self._consumer is None:
            try:
                self._consumer = AIOKafkaConsumer(
                    self.topic,
                    bootstrap_servers=self.bootstrap_servers,
                    group_id=self.group_id,
                    auto_offset_reset="earliest",
                    enable_auto_commit=False,  # Manual commit for better control
                    value_deserializer=lambda m: json.loads(m.decode("utf-8")),
                    key_deserializer=lambda k: k.decode("utf-8") if k else None,
                    # Consumer settings
                    fetch_min_bytes=1,
                    fetch_max_wait_ms=500,
                    max_poll_records=100,
                )
                await self._consumer.start()
                logger.info(f"Kafka consumer started for topic: {self.topic}")
            except AIOKafkaError as e:
                raise KafkaError(f"Failed to start Kafka consumer: {e}") from e

    def get_admin_client(self) -> KafkaAdminClient:
        """Get Kafka admin client (synchronous)."""
        if self._admin_client is None:
            try:
                self._admin_client = KafkaAdminClient(
                    bootstrap_servers=self.bootstrap_servers,
                    client_id="shankha-admin",
                )
                logger.info("Kafka admin client created")
            except SyncKafkaError as e:
                raise KafkaError(f"Failed to create Kafka admin client: {e}") from e
        return self._admin_client

    async def create_topic(
        self,
        topic_name: Optional[str] = None,
        num_partitions: int = 3,
        replication_factor: int = 1,
    ) -> None:
        """Create Kafka topic if it doesn't exist."""
        topic_name = topic_name or self.topic
        admin_client = self.get_admin_client()

        topic_list = [
            NewTopic(
                name=topic_name,
                num_partitions=num_partitions,
                replication_factor=replication_factor,
                topic_configs={
                    "cleanup.policy": "delete",
                    "retention.ms": str(7 * 24 * 60 * 60 * 1000),  # 7 days
                    "compression.type": "snappy",
                },
            )
        ]

        try:
            future_map = admin_client.create_topics(topic_list, validate_only=False)
            for topic, future in future_map.items():
                future.result()  # Block until topic is created
                logger.info(f"Topic '{topic}' created successfully")
        except TopicAlreadyExistsError:
            logger.info(f"Topic '{topic_name}' already exists")
        except SyncKafkaError as e:
            raise KafkaError(f"Failed to create topic '{topic_name}': {e}") from e

    async def send_notification(
        self, notification_data: Dict[str, Any], device_id: str
    ) -> None:
        """Send notification to Kafka topic."""
        if self._producer is None:
            await self.start_producer()

        try:
            await self._producer.send(
                self.topic, value=notification_data, key=device_id
            )  # Use device_id as partition key
            logger.debug(f"Sent notification to Kafka: {notification_data['notification_id']}")
        except AIOKafkaError as e:
            raise KafkaError(f"Failed to send notification to Kafka: {e}") from e

    async def consume_notifications(self) -> AsyncGenerator[Dict[str, Any], None]:
        """Consume notifications from Kafka topic."""
        if self._consumer is None:
            await self.start_consumer()

        try:
            async for message in self._consumer:
                try:
                    logger.debug(
                        f"Received message from Kafka: partition={message.partition}, "
                        f"offset={message.offset}, key={message.key}"
                    )
                    yield {
                        "data": message.value,
                        "key": message.key,
                        "partition": message.partition,
                        "offset": message.offset,
                        "timestamp": message.timestamp,
                    }
                    # Manually commit after successful processing
                    await self._consumer.commit()
                except Exception as e:
                    logger.error(f"Error processing Kafka message: {e}")
                    # Don't commit on error, message will be retried
                    continue
        except AIOKafkaError as e:
            raise KafkaError(f"Error consuming from Kafka: {e}") from e

    async def get_topic_info(self) -> Dict[str, Any]:
        """Get information about the topic."""
        admin_client = self.get_admin_client()
        try:
            metadata = admin_client.describe_topics([self.topic])
            topic_info = metadata[self.topic]
            return {
                "topic": self.topic,
                "partitions": len(topic_info.partitions),
                "replicas": len(topic_info.partitions[0].replicas) if topic_info.partitions else 0,
            }
        except SyncKafkaError as e:
            raise KafkaError(f"Failed to get topic info: {e}") from e

    async def stop(self) -> None:
        """Stop Kafka producer and consumer."""
        if self._producer:
            await self._producer.stop()
            self._producer = None
            logger.info("Kafka producer stopped")

        if self._consumer:
            await self._consumer.stop()
            self._consumer = None
            logger.info("Kafka consumer stopped")

        if self._admin_client:
            self._admin_client.close()
            self._admin_client = None
            logger.info("Kafka admin client closed")


# Global Kafka manager instance
kafka_manager = KafkaManager()


async def init_kafka() -> None:
    """Initialize Kafka topics and connections."""
    try:
        await kafka_manager.create_topic()
        logger.info("Kafka initialization completed")
    except KafkaError as e:
        logger.error(f"Failed to initialize Kafka: {e}")
        raise