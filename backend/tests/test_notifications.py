"""
Tests for notifications API endpoints.
"""

import pytest
from datetime import datetime, timedelta
from fastapi import status


class TestNotificationsCreate:
    """Tests for creating notifications."""
    
    def test_create_notification_success(self, client, registered_device, sample_notification_data):
        """Test successful notification creation."""
        notification_data = sample_notification_data.copy()
        notification_data["device_id"] = registered_device["id"]
        
        response = client.post("/api/v1/notifications/", json=notification_data)
        
        assert response.status_code == status.HTTP_201_CREATED
        data = response.json()
        
        assert "id" in data
        assert data["device_id"] == registered_device["id"]
        assert data["title"] == notification_data["title"]
        assert data["message"] == notification_data["message"]
        assert data["priority"] == notification_data["priority"]
        assert data["category"] == notification_data["category"]
        assert data["is_delivered"] is False
        assert data["is_acknowledged"] is False
        assert "created_at" in data
    
    def test_create_notification_with_ttl(self, client, registered_device):
        """Test creating notification with TTL."""
        notification_data = {
            "device_id": registered_device["id"],
            "title": "TTL Test",
            "message": "This notification expires",
            "priority": "high",
            "ttl_hours": 24
        }
        
        response = client.post("/api/v1/notifications/", json=notification_data)
        
        assert response.status_code == status.HTTP_201_CREATED
        data = response.json()
        
        assert "expires_at" in data
        assert data["expires_at"] is not None
    
    def test_create_notification_with_metadata(self, client, registered_device):
        """Test creating notification with metadata."""
        metadata = {"custom_field": "value", "number": 42}
        notification_data = {
            "device_id": registered_device["id"],
            "title": "Metadata Test",
            "message": "This has metadata",
            "priority": "normal",
            "metadata": metadata
        }
        
        response = client.post("/api/v1/notifications/", json=notification_data)
        
        assert response.status_code == status.HTTP_201_CREATED
        data = response.json()
        
        assert data["metadata"] == metadata
    
    def test_create_notification_invalid_data(self, client):
        """Test creating notification with invalid data."""
        invalid_data = {
            "device_id": "",  # Empty device_id
            "title": "",      # Empty title
            "message": "",    # Empty message
        }
        
        response = client.post("/api/v1/notifications/", json=invalid_data)
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
    
    def test_create_notification_invalid_priority(self, client, registered_device):
        """Test creating notification with invalid priority."""
        notification_data = {
            "device_id": registered_device["id"],
            "title": "Test",
            "message": "Test message",
            "priority": "invalid_priority"
        }
        
        response = client.post("/api/v1/notifications/", json=notification_data)
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY


class TestNotificationsList:
    """Tests for listing notifications."""
    
    def test_list_notifications_empty(self, client):
        """Test listing notifications when none exist."""
        response = client.get("/api/v1/notifications/")
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        
        assert data["notifications"] == []
        assert data["total"] == 0
        assert data["page"] == 1
        assert data["per_page"] == 50
        assert data["has_next"] is False
        assert data["has_prev"] is False
    
    def test_list_notifications_with_data(self, client, multiple_notifications):
        """Test listing notifications with data."""
        response = client.get("/api/v1/notifications/")
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        
        assert len(data["notifications"]) == 4
        assert data["total"] == 4
        assert data["page"] == 1
        assert data["per_page"] == 50
        assert data["has_next"] is False
        assert data["has_prev"] is False
    
    def test_list_notifications_filter_by_device(self, client, multiple_notifications, registered_device):
        """Test filtering notifications by device ID."""
        response = client.get(f"/api/v1/notifications/?device_id={registered_device['id']}")
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        
        assert len(data["notifications"]) == 4
        for notification in data["notifications"]:
            assert notification["device_id"] == registered_device["id"]
    
    def test_list_notifications_filter_by_priority(self, client, multiple_notifications):
        """Test filtering notifications by priority."""
        response = client.get("/api/v1/notifications/?priority=high")
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        
        assert len(data["notifications"]) == 1
        assert data["notifications"][0]["priority"] == "high"
    
    def test_list_notifications_pagination(self, client, multiple_notifications):
        """Test notification pagination."""
        response = client.get("/api/v1/notifications/?per_page=2&page=1")
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        
        assert len(data["notifications"]) == 2
        assert data["total"] == 4
        assert data["page"] == 1
        assert data["per_page"] == 2
        assert data["has_next"] is True
        assert data["has_prev"] is False
        
        # Test second page
        response = client.get("/api/v1/notifications/?per_page=2&page=2")
        data = response.json()
        
        assert len(data["notifications"]) == 2
        assert data["page"] == 2
        assert data["has_next"] is False
        assert data["has_prev"] is True


class TestNotificationDetails:
    """Tests for notification detail operations."""
    
    def test_get_notification_success(self, client, created_notification):
        """Test getting a specific notification."""
        notification_id = created_notification["id"]
        
        response = client.get(f"/api/v1/notifications/{notification_id}")
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        
        assert data["id"] == notification_id
        assert data["title"] == created_notification["title"]
        assert data["message"] == created_notification["message"]
    
    def test_get_notification_not_found(self, client):
        """Test getting a non-existent notification."""
        response = client.get("/api/v1/notifications/non-existent-id")
        
        assert response.status_code == status.HTTP_404_NOT_FOUND
        data = response.json()
        assert "not found" in data["detail"].lower()
    
    def test_update_notification_success(self, client, created_notification):
        """Test updating notification status."""
        notification_id = created_notification["id"]
        update_data = {
            "is_delivered": True,
            "is_acknowledged": True,
            "delivered_at": datetime.utcnow().isoformat(),
            "acknowledged_at": datetime.utcnow().isoformat()
        }
        
        response = client.patch(f"/api/v1/notifications/{notification_id}", json=update_data)
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        
        assert data["is_delivered"] is True
        assert data["is_acknowledged"] is True
        assert data["delivered_at"] is not None
        assert data["acknowledged_at"] is not None
    
    def test_update_notification_not_found(self, client):
        """Test updating a non-existent notification."""
        update_data = {"is_delivered": True}
        
        response = client.patch("/api/v1/notifications/non-existent-id", json=update_data)
        
        assert response.status_code == status.HTTP_404_NOT_FOUND
    
    def test_delete_notification_success(self, client, created_notification):
        """Test deleting a notification."""
        notification_id = created_notification["id"]
        
        response = client.delete(f"/api/v1/notifications/{notification_id}")
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["success"] is True
        
        # Verify notification is deleted
        response = client.get(f"/api/v1/notifications/{notification_id}")
        assert response.status_code == status.HTTP_404_NOT_FOUND
    
    def test_delete_notification_not_found(self, client):
        """Test deleting a non-existent notification."""
        response = client.delete("/api/v1/notifications/non-existent-id")
        
        assert response.status_code == status.HTTP_404_NOT_FOUND


class TestNotificationSend:
    """Tests for sending notifications immediately."""
    
    def test_send_notification_success(self, client, registered_device, sample_notification_data):
        """Test sending a notification immediately."""
        notification_data = sample_notification_data.copy()
        notification_data["device_id"] = registered_device["id"]
        
        response = client.post("/api/v1/notifications/send", json=notification_data)
        
        assert response.status_code == status.HTTP_201_CREATED
        data = response.json()
        
        assert data["is_delivered"] is True
        assert data["delivered_at"] is not None
        assert data["delivery_attempts"] == 1


class TestNotificationStats:
    """Tests for notification statistics."""
    
    def test_device_notification_stats_empty(self, client, registered_device):
        """Test getting stats for device with no notifications."""
        device_id = registered_device["id"]
        
        response = client.get(f"/api/v1/notifications/device/{device_id}/stats")
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        
        assert data["device_id"] == device_id
        assert data["total_notifications"] == 0
        assert data["delivered_notifications"] == 0
        assert data["acknowledged_notifications"] == 0
        assert data["pending_notifications"] == 0
        assert data["last_notification_at"] is None
        assert data["delivery_success_rate"] == 0.0
    
    def test_device_notification_stats_with_data(self, client, multiple_notifications, registered_device):
        """Test getting stats for device with notifications."""
        device_id = registered_device["id"]
        
        # Mark some notifications as delivered and acknowledged
        notifications = multiple_notifications
        client.patch(f"/api/v1/notifications/{notifications[0]['id']}", 
                    json={"is_delivered": True})
        client.patch(f"/api/v1/notifications/{notifications[1]['id']}", 
                    json={"is_delivered": True, "is_acknowledged": True})
        
        response = client.get(f"/api/v1/notifications/device/{device_id}/stats")
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        
        assert data["device_id"] == device_id
        assert data["total_notifications"] == 4
        assert data["delivered_notifications"] == 2
        assert data["acknowledged_notifications"] == 1
        assert data["pending_notifications"] == 2
        assert data["last_notification_at"] is not None
        assert data["delivery_success_rate"] == 0.5