"""
Tests for devices API endpoints.
"""

import pytest
from datetime import datetime
from fastapi import status


class TestDeviceRegistration:
    """Tests for device registration."""
    
    def test_register_device_success(self, client, sample_device_data):
        """Test successful device registration."""
        response = client.post("/api/v1/devices/register", json=sample_device_data)
        
        assert response.status_code == status.HTTP_201_CREATED
        data = response.json()
        
        assert "id" in data
        assert data["name"] == sample_device_data["name"]
        assert data["registration_token"] == sample_device_data["registration_token"]
        assert data["status"] == "active"
        assert data["os_version"] == sample_device_data["os_version"]
        assert data["app_version"] == sample_device_data["app_version"]
        assert data["device_model"] == sample_device_data["device_model"]
        assert "created_at" in data
        assert "updated_at" in data
        assert "last_seen" in data
    
    def test_register_device_duplicate_token(self, client, sample_device_data):
        """Test registering device with existing registration token updates the existing device."""
        # Register device first time
        response1 = client.post("/api/v1/devices/register", json=sample_device_data)
        assert response1.status_code == status.HTTP_201_CREATED
        device1 = response1.json()
        
        # Register again with same token but different name
        updated_data = sample_device_data.copy()
        updated_data["name"] = "Updated Device Name"
        
        response2 = client.post("/api/v1/devices/register", json=updated_data)
        assert response2.status_code == status.HTTP_201_CREATED
        device2 = response2.json()
        
        # Should be same device ID but updated info
        assert device1["id"] == device2["id"]
        assert device2["name"] == "Updated Device Name"
        assert device2["status"] == "active"
    
    def test_register_device_invalid_data(self, client):
        """Test device registration with invalid data."""
        invalid_data = {
            "name": "",  # Empty name
            "registration_token": "short",  # Too short
        }
        
        response = client.post("/api/v1/devices/register", json=invalid_data)
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
    
    def test_register_device_minimal_data(self, client):
        """Test device registration with minimal required data."""
        minimal_data = {
            "name": "Minimal Device",
            "registration_token": "minimal-token-123456"
        }
        
        response = client.post("/api/v1/devices/register", json=minimal_data)
        
        assert response.status_code == status.HTTP_201_CREATED
        data = response.json()
        
        assert data["name"] == minimal_data["name"]
        assert data["registration_token"] == minimal_data["registration_token"]
        assert data["os_version"] is None
        assert data["app_version"] is None
        assert data["device_model"] is None


class TestDevicesList:
    """Tests for listing devices."""
    
    def test_list_devices_empty(self, client):
        """Test listing devices when none exist."""
        response = client.get("/api/v1/devices/")
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        
        assert data["devices"] == []
        assert data["total"] == 0
        assert data["page"] == 1
        assert data["per_page"] == 50
        assert data["has_next"] is False
        assert data["has_prev"] is False
    
    def test_list_devices_with_data(self, client, multiple_devices):
        """Test listing devices with data."""
        response = client.get("/api/v1/devices/")
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        
        assert len(data["devices"]) == 3
        assert data["total"] == 3
        assert data["page"] == 1
        assert data["per_page"] == 50
        assert data["has_next"] is False
        assert data["has_prev"] is False
    
    def test_list_devices_filter_by_status(self, client, multiple_devices):
        """Test filtering devices by status."""
        # Update one device to inactive status
        device_id = multiple_devices[0]["id"]
        client.patch(f"/api/v1/devices/{device_id}", json={"status": "inactive"})
        
        # Filter for active devices
        response = client.get("/api/v1/devices/?status=active")
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        
        assert len(data["devices"]) == 2
        for device in data["devices"]:
            assert device["status"] == "active"
        
        # Filter for inactive devices
        response = client.get("/api/v1/devices/?status=inactive")
        data = response.json()
        
        assert len(data["devices"]) == 1
        assert data["devices"][0]["status"] == "inactive"
    
    def test_list_devices_filter_by_name(self, client, multiple_devices):
        """Test filtering devices by name contains."""
        response = client.get("/api/v1/devices/?name_contains=Device 1")
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        
        assert len(data["devices"]) == 1
        assert "Device 1" in data["devices"][0]["name"]
    
    def test_list_devices_pagination(self, client, multiple_devices):
        """Test device pagination."""
        response = client.get("/api/v1/devices/?per_page=2&page=1")
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        
        assert len(data["devices"]) == 2
        assert data["total"] == 3
        assert data["page"] == 1
        assert data["per_page"] == 2
        assert data["has_next"] is True
        assert data["has_prev"] is False
        
        # Test second page
        response = client.get("/api/v1/devices/?per_page=2&page=2")
        data = response.json()
        
        assert len(data["devices"]) == 1
        assert data["page"] == 2
        assert data["has_next"] is False
        assert data["has_prev"] is True


class TestDeviceDetails:
    """Tests for device detail operations."""
    
    def test_get_device_success(self, client, registered_device):
        """Test getting a specific device."""
        device_id = registered_device["id"]
        
        response = client.get(f"/api/v1/devices/{device_id}")
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        
        assert data["id"] == device_id
        assert data["name"] == registered_device["name"]
    
    def test_get_device_not_found(self, client):
        """Test getting a non-existent device."""
        response = client.get("/api/v1/devices/non-existent-id")
        
        assert response.status_code == status.HTTP_404_NOT_FOUND
        data = response.json()
        assert "not found" in data["detail"].lower()
    
    def test_update_device_success(self, client, registered_device):
        """Test updating device information."""
        device_id = registered_device["id"]
        update_data = {
            "name": "Updated Device Name",
            "status": "inactive",
            "os_version": "Android 15",
            "app_version": "0.2.0"
        }
        
        response = client.patch(f"/api/v1/devices/{device_id}", json=update_data)
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        
        assert data["name"] == update_data["name"]
        assert data["status"] == update_data["status"]
        assert data["os_version"] == update_data["os_version"]
        assert data["app_version"] == update_data["app_version"]
    
    def test_update_device_partial(self, client, registered_device):
        """Test partial device update."""
        device_id = registered_device["id"]
        original_name = registered_device["name"]
        
        update_data = {"status": "suspended"}
        
        response = client.patch(f"/api/v1/devices/{device_id}", json=update_data)
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        
        assert data["status"] == "suspended"
        assert data["name"] == original_name  # Should remain unchanged
    
    def test_update_device_not_found(self, client):
        """Test updating a non-existent device."""
        update_data = {"name": "Updated Name"}
        
        response = client.patch("/api/v1/devices/non-existent-id", json=update_data)
        
        assert response.status_code == status.HTTP_404_NOT_FOUND
    
    def test_delete_device_success(self, client, registered_device):
        """Test deleting a device."""
        device_id = registered_device["id"]
        
        response = client.delete(f"/api/v1/devices/{device_id}")
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["success"] is True
        
        # Verify device is deleted
        response = client.get(f"/api/v1/devices/{device_id}")
        assert response.status_code == status.HTTP_404_NOT_FOUND
    
    def test_delete_device_not_found(self, client):
        """Test deleting a non-existent device."""
        response = client.delete("/api/v1/devices/non-existent-id")
        
        assert response.status_code == status.HTTP_404_NOT_FOUND


class TestDeviceHeartbeat:
    """Tests for device heartbeat functionality."""
    
    def test_device_heartbeat_success(self, client, registered_device):
        """Test sending device heartbeat."""
        device_id = registered_device["id"]
        
        response = client.post(f"/api/v1/devices/{device_id}/heartbeat")
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["success"] is True
        assert "heartbeat received" in data["message"].lower()
        
        # Verify device status is updated
        device_response = client.get(f"/api/v1/devices/{device_id}")
        device_data = device_response.json()
        assert device_data["status"] == "active"
    
    def test_device_heartbeat_with_data(self, client, registered_device):
        """Test sending heartbeat with additional data."""
        device_id = registered_device["id"]
        heartbeat_data = {
            "app_version": "0.2.0",
            "connection_type": "wifi"
        }
        
        response = client.post(f"/api/v1/devices/{device_id}/heartbeat", json=heartbeat_data)
        
        assert response.status_code == status.HTTP_200_OK
        
        # Verify app version is updated
        device_response = client.get(f"/api/v1/devices/{device_id}")
        device_data = device_response.json()
        assert device_data["app_version"] == "0.2.0"
    
    def test_device_heartbeat_not_found(self, client):
        """Test heartbeat for non-existent device."""
        response = client.post("/api/v1/devices/non-existent-id/heartbeat")
        
        assert response.status_code == status.HTTP_404_NOT_FOUND


class TestDeviceStats:
    """Tests for device statistics."""
    
    def test_device_stats_without_notifications(self, client, registered_device):
        """Test getting device stats without notifications."""
        device_id = registered_device["id"]
        
        response = client.get(f"/api/v1/devices/{device_id}/stats")
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        
        assert data["device_id"] == device_id
        assert data["device_name"] == registered_device["name"]
        assert data["device_status"] == registered_device["status"]
        assert data["total_notifications"] == 0
        assert data["delivered_notifications"] == 0
        assert data["acknowledged_notifications"] == 0
        assert data["pending_notifications"] == 0
        assert data["last_notification_at"] is None
        assert data["delivery_success_rate"] == 0.0
    
    def test_device_stats_with_notifications(self, client, multiple_notifications, registered_device):
        """Test getting device stats with notifications."""
        device_id = registered_device["id"]
        
        # Mark some notifications as delivered
        notifications = multiple_notifications
        client.patch(f"/api/v1/notifications/{notifications[0]['id']}", 
                    json={"is_delivered": True})
        client.patch(f"/api/v1/notifications/{notifications[1]['id']}", 
                    json={"is_delivered": True, "is_acknowledged": True})
        
        response = client.get(f"/api/v1/devices/{device_id}/stats")
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        
        assert data["total_notifications"] == 4
        assert data["delivered_notifications"] == 2
        assert data["acknowledged_notifications"] == 1
        assert data["pending_notifications"] == 2
        assert data["last_notification_at"] is not None
        assert data["delivery_success_rate"] == 0.5
    
    def test_device_stats_not_found(self, client):
        """Test stats for non-existent device."""
        response = client.get("/api/v1/devices/non-existent-id/stats")
        
        assert response.status_code == status.HTTP_404_NOT_FOUND


class TestDeviceTestNotification:
    """Tests for sending test notifications to devices."""
    
    def test_send_test_notification_success(self, client, registered_device):
        """Test sending test notification to device."""
        device_id = registered_device["id"]
        
        response = client.post(f"/api/v1/devices/{device_id}/test")
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["success"] is True
        assert "test notification sent" in data["message"].lower()
        
        # Verify notification was created
        notifications_response = client.get(f"/api/v1/notifications/?device_id={device_id}")
        notifications_data = notifications_response.json()
        
        assert len(notifications_data["notifications"]) == 1
        notification = notifications_data["notifications"][0]
        assert notification["title"] == "Test Notification"
        assert notification["category"] == "test"
    
    def test_send_test_notification_not_found(self, client):
        """Test sending test notification to non-existent device."""
        response = client.post("/api/v1/devices/non-existent-id/test")
        
        assert response.status_code == status.HTTP_404_NOT_FOUND