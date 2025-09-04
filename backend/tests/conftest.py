"""
Pytest configuration and fixtures.
"""

import asyncio
import os
from typing import Dict, Generator
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient
from testcontainers.kafka import KafkaContainer

from main import app
from api.notifications import notifications_storage
from api.devices import devices_storage


@pytest.fixture(scope="session")
def event_loop():
    """Create an instance of the default event loop for the test session."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture(scope="session")
def kafka_container():
    """Start Kafka container for testing."""
    with KafkaContainer() as kafka:
        # Wait for Kafka to be ready
        kafka.start()
        
        # Set environment variables for the app to use test Kafka
        original_bootstrap_servers = os.environ.get('KAFKA_BOOTSTRAP_SERVERS')
        os.environ['KAFKA_BOOTSTRAP_SERVERS'] = kafka.get_bootstrap_server()
        
        yield kafka
        
        # Restore original environment
        if original_bootstrap_servers:
            os.environ['KAFKA_BOOTSTRAP_SERVERS'] = original_bootstrap_servers
        else:
            os.environ.pop('KAFKA_BOOTSTRAP_SERVERS', None)


@pytest.fixture
def client(kafka_container):
    """Create a test client for the FastAPI app with Kafka container."""
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture(autouse=True)
def clean_storage():
    """Clean up in-memory storage before each test."""
    notifications_storage.clear()
    devices_storage.clear()
    yield
    notifications_storage.clear()
    devices_storage.clear()


@pytest.fixture
def mock_service_discovery():
    """Mock service discovery to avoid network operations in tests."""
    with patch('core.discovery.start_service_discovery') as mock_start, \
         patch('core.discovery.stop_service_discovery') as mock_stop:
        yield mock_start, mock_stop


@pytest.fixture
def sample_device_data():
    """Sample device data for testing."""
    return {
        "name": "Test Device",
        "registration_token": "test-token-12345",
        "os_version": "Android 14",
        "app_version": "0.1.0",
        "device_model": "Pixel 8"
    }


@pytest.fixture
def sample_notification_data():
    """Sample notification data for testing."""
    return {
        "device_id": "test-device-id",
        "title": "Test Notification",
        "message": "This is a test notification message",
        "priority": "normal",
        "category": "test"
    }


@pytest.fixture
def registered_device(client, sample_device_data):
    """Create a registered device for testing."""
    response = client.post("/api/v1/devices/register", json=sample_device_data)
    assert response.status_code == 201
    return response.json()


@pytest.fixture
def created_notification(client, registered_device, sample_notification_data):
    """Create a notification for testing."""
    notification_data = sample_notification_data.copy()
    notification_data["device_id"] = registered_device["id"]
    
    response = client.post("/api/v1/notifications/", json=notification_data)
    assert response.status_code == 201
    return response.json()


@pytest.fixture
def multiple_devices(client, sample_device_data):
    """Create multiple devices for testing."""
    devices = []
    for i in range(3):
        device_data = sample_device_data.copy()
        device_data["name"] = f"Test Device {i+1}"
        device_data["registration_token"] = f"token-{i+1}"
        
        response = client.post("/api/v1/devices/register", json=device_data)
        assert response.status_code == 201
        devices.append(response.json())
    
    return devices


@pytest.fixture
def multiple_notifications(client, registered_device):
    """Create multiple notifications for testing."""
    notifications = []
    priorities = ["low", "normal", "high", "urgent"]
    
    for i in range(4):
        notification_data = {
            "device_id": registered_device["id"],
            "title": f"Test Notification {i+1}",
            "message": f"Test message {i+1}",
            "priority": priorities[i],
            "category": f"category-{i+1}"
        }
        
        response = client.post("/api/v1/notifications/", json=notification_data)
        assert response.status_code == 201
        notifications.append(response.json())
    
    return notifications