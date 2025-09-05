"""
Core configuration settings for Shankha backend.
"""

import os
from functools import lru_cache
from typing import Optional

from pydantic import Field
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings."""

    # Server configuration
    app_name: str = "Shankha"
    app_version: str = "0.1.0"
    debug: bool = Field(default=False, description="Enable debug mode")
    host: str = Field(default="0.0.0.0", description="Server host")
    port: int = Field(default=7845, description="Server port (Shankha default)")

    # Service discovery configuration
    service_discovery_enabled: bool = Field(default=True, description="Enable mDNS service discovery")
    service_name: str = Field(default="shankha-server", description="mDNS service name")
    service_type: str = Field(default="_shankha._tcp.local.", description="mDNS service type")
    discovery_port: int = Field(default=7845, description="Port advertised for discovery")
    advertise_address: Optional[str] = Field(
        default=None, 
        description="IP address to advertise for discovery (auto-detect if not set)"
    )

    # Database configuration
    database_url: str = Field(
        default="sqlite:///./shankha.db", description="Database connection URL"
    )

    # Kafka configuration
    kafka_bootstrap_servers: str = Field(
        default="localhost:9092", description="Kafka bootstrap servers"
    )
    kafka_topic: str = Field(
        default="shankha-notifications", description="Kafka topic for notifications"
    )
    kafka_group_id: str = Field(
        default="shankha-consumers", description="Kafka consumer group ID"
    )

    # Security (for future use)
    secret_key: Optional[str] = Field(default=None, description="Secret key for JWT tokens")
    algorithm: str = Field(default="HS256", description="JWT algorithm")
    access_token_expire_minutes: int = Field(
        default=30, description="Access token expiration time in minutes"
    )

    # Notification settings
    max_notifications_per_device: int = Field(
        default=1000, description="Maximum notifications to keep per device"
    )
    notification_ttl_days: int = Field(
        default=30, description="Notification time-to-live in days"
    )

    # WebSocket settings
    websocket_heartbeat_interval: int = Field(
        default=30, description="WebSocket heartbeat interval in seconds"
    )

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()


# Global settings instance
settings = get_settings()