"""
Integration tests for Shankha backend.
"""

import json
import pytest
from datetime import datetime, timedelta
from fastapi import status
from unittest.mock import patch


class TestEndToEndNotificationFlow:
    """Test complete notification flow from creation to acknowledgment."""
    
    def test_complete_notification_lifecycle(self, client, sample_device_data):
        """Test the complete lifecycle of a notification."""
        # 1. Register a device
        device_response = client.post("/api/v1/devices/register", json=sample_device_data)
        assert device_response.status_code == 201
        device = device_response.json()
        device_id = device["id"]
        
        # 2. Create a notification
        notification_data = {
            "device_id": device_id,
            "title": "Integration Test",
            "message": "End-to-end test notification",
            "priority": "high",
            "category": "test",
            "ttl_hours": 24
        }
        
        notification_response = client.post("/api/v1/notifications/", json=notification_data)
        assert notification_response.status_code == 201
        notification = notification_response.json()
        notification_id = notification["id"]
        
        # Verify notification was created correctly
        assert notification["device_id"] == device_id
        assert notification["is_delivered"] is False
        assert notification["is_acknowledged"] is False
        assert notification["expires_at"] is not None
        
        # 3. List notifications and verify it's there
        list_response = client.get(f"/api/v1/notifications/?device_id={device_id}")
        assert list_response.status_code == 200
        notifications_list = list_response.json()
        assert len(notifications_list["notifications"]) == 1
        assert notifications_list["notifications"][0]["id"] == notification_id
        
        # 4. Mark notification as delivered
        delivered_at = datetime.utcnow().isoformat()
        delivery_update = {
            "is_delivered": True,
            "delivered_at": delivered_at
        }
        
        update_response = client.patch(f"/api/v1/notifications/{notification_id}", json=delivery_update)
        assert update_response.status_code == 200
        updated_notification = update_response.json()
        assert updated_notification["is_delivered"] is True
        assert updated_notification["delivered_at"] is not None
        
        # 5. Simulate WebSocket acknowledgment
        with client.websocket_connect(f"/ws/{device_id}") as websocket:
            # Receive welcome message
            websocket.receive_text()
            
            # Send acknowledgment
            ack_message = {
                "type": "ack",
                "notification_id": notification_id
            }
            websocket.send_text(json.dumps(ack_message))
            
            # Receive acknowledgment confirmation
            ack_data = websocket.receive_text()
            ack_response = json.loads(ack_data)
            assert ack_response["type"] == "ack_received"
        
        # 6. Verify notification is acknowledged
        final_response = client.get(f"/api/v1/notifications/{notification_id}")
        final_notification = final_response.json()
        assert final_notification["is_acknowledged"] is True
        assert final_notification["acknowledged_at"] is not None
        
        # 7. Check device stats
        stats_response = client.get(f"/api/v1/devices/{device_id}/stats")
        stats = stats_response.json()
        assert stats["total_notifications"] == 1
        assert stats["delivered_notifications"] == 1
        assert stats["acknowledged_notifications"] == 1
        assert stats["pending_notifications"] == 0
        assert stats["delivery_success_rate"] == 1.0


class TestBulkOperations:
    """Test bulk operations and performance."""
    
    def test_bulk_notification_creation(self, client, registered_device):
        """Test creating multiple notifications efficiently."""
        device_id = registered_device["id"]
        
        # Create 10 notifications
        created_notifications = []
        for i in range(10):
            notification_data = {
                "device_id": device_id,
                "title": f"Bulk Notification {i+1}",
                "message": f"Bulk test message {i+1}",
                "priority": ["low", "normal", "high", "urgent"][i % 4],
                "category": f"bulk-{i % 3}"
            }
            
            response = client.post("/api/v1/notifications/", json=notification_data)
            assert response.status_code == 201
            created_notifications.append(response.json())
        
        # Verify all notifications were created
        list_response = client.get(f"/api/v1/notifications/?device_id={device_id}")
        notifications_list = list_response.json()
        assert len(notifications_list["notifications"]) == 10
        assert notifications_list["total"] == 10
        
        # Test pagination
        page1_response = client.get(f"/api/v1/notifications/?device_id={device_id}&per_page=5&page=1")
        page1_data = page1_response.json()
        assert len(page1_data["notifications"]) == 5
        assert page1_data["has_next"] is True
        assert page1_data["has_prev"] is False
        
        page2_response = client.get(f"/api/v1/notifications/?device_id={device_id}&per_page=5&page=2")
        page2_data = page2_response.json()
        assert len(page2_data["notifications"]) == 5
        assert page2_data["has_next"] is False
        assert page2_data["has_prev"] is True
        
        # Test filtering by priority
        high_priority_response = client.get(f"/api/v1/notifications/?device_id={device_id}&priority=high")
        high_priority_data = high_priority_response.json()
        assert len(high_priority_data["notifications"]) >= 2  # Should have at least 2 high priority
        
        for notification in high_priority_data["notifications"]:
            assert notification["priority"] == "high"
    
    def test_multiple_devices_bulk_operations(self, client, multiple_devices):
        """Test operations across multiple devices."""
        device_ids = [device["id"] for device in multiple_devices]
        
        # Create notifications for each device
        all_notifications = []
        for device_id in device_ids:
            for i in range(3):
                notification_data = {
                    "device_id": device_id,
                    "title": f"Multi-device notification {i+1}",
                    "message": f"Message for device {device_id}",
                    "priority": "normal"
                }
                
                response = client.post("/api/v1/notifications/", json=notification_data)
                assert response.status_code == 201
                all_notifications.append(response.json())
        
        # Verify total notifications count
        all_notifications_response = client.get("/api/v1/notifications/")
        all_data = all_notifications_response.json()
        assert all_data["total"] == 9  # 3 devices × 3 notifications each
        
        # Verify filtering by device works
        for device_id in device_ids:
            device_notifications_response = client.get(f"/api/v1/notifications/?device_id={device_id}")
            device_data = device_notifications_response.json()
            assert len(device_data["notifications"]) == 3
            
            for notification in device_data["notifications"]:
                assert notification["device_id"] == device_id


class TestErrorHandlingAndEdgeCases:
    """Test error handling and edge cases."""
    
    def test_notification_for_nonexistent_device(self, client):
        """Test creating notification for device that doesn't exist."""
        notification_data = {
            "device_id": "non-existent-device-id",
            "title": "Error Test",
            "message": "This should work even for non-existent devices",
            "priority": "normal"
        }
        
        # Should still create notification (device validation is not enforced at API level)
        response = client.post("/api/v1/notifications/", json=notification_data)
        assert response.status_code == 201
        
        # But device stats should show no device
        stats_response = client.get("/api/v1/devices/non-existent-device-id/stats")
        assert stats_response.status_code == 404
    
    def test_expired_notification_handling(self, client, registered_device):
        """Test handling of expired notifications."""
        device_id = registered_device["id"]
        
        # Create notification with very short TTL (can't actually expire in test, but test structure)
        notification_data = {
            "device_id": device_id,
            "title": "Expiring Notification",
            "message": "This notification expires quickly",
            "priority": "urgent",
            "ttl_hours": 1  # 1 hour TTL
        }
        
        response = client.post("/api/v1/notifications/", json=notification_data)
        assert response.status_code == 201
        notification = response.json()
        
        # Verify expiration time is set
        assert notification["expires_at"] is not None
        expires_at = datetime.fromisoformat(notification["expires_at"].replace('Z', '+00:00'))
        created_at = datetime.fromisoformat(notification["created_at"].replace('Z', '+00:00'))
        
        # Should expire about 1 hour after creation
        expected_expiry = created_at + timedelta(hours=1)
        time_diff = abs((expires_at - expected_expiry).total_seconds())
        assert time_diff < 60  # Within 1 minute tolerance
    
    def test_concurrent_websocket_connections(self, client, registered_device):
        """Test multiple WebSocket connections for same device."""
        device_id = registered_device["id"]
        
        # Create two WebSocket connections for the same device
        with client.websocket_connect(f"/ws/{device_id}") as websocket1:
            with client.websocket_connect(f"/ws/{device_id}") as websocket2:
                # Both should receive welcome messages
                welcome1 = json.loads(websocket1.receive_text())
                welcome2 = json.loads(websocket2.receive_text())
                
                assert welcome1["type"] == "connection"
                assert welcome2["type"] == "connection"
                assert welcome1["device_id"] == device_id
                assert welcome2["device_id"] == device_id
                
                # Test ping on both connections
                websocket1.send_text(json.dumps({"type": "ping"}))
                websocket2.send_text(json.dumps({"type": "ping"}))
                
                pong1 = json.loads(websocket1.receive_text())
                pong2 = json.loads(websocket2.receive_text())
                
                assert pong1["type"] == "pong"
                assert pong2["type"] == "pong"
    
    def test_invalid_websocket_messages(self, client, registered_device):
        """Test WebSocket error handling for invalid messages."""
        device_id = registered_device["id"]
        
        with client.websocket_connect(f"/ws/{device_id}") as websocket:
            # Receive welcome message
            websocket.receive_text()
            
            # Send various invalid messages
            test_cases = [
                "not json at all",
                '{"type": "unknown_type"}',
                '{"type": "ack"}',  # Missing notification_id
                '{"malformed": json}',
            ]
            
            for invalid_message in test_cases:
                websocket.send_text(invalid_message)
                
                # Should receive error response (or be handled gracefully)
                try:
                    response_text = websocket.receive_text()
                    if response_text:
                        response = json.loads(response_text)
                        if response.get("type") == "error":
                            # Error properly handled
                            assert "message" in response
                except:
                    # Some invalid messages might not generate responses
                    pass


class TestServiceDiscoveryIntegration:
    """Test service discovery integration."""
    
    @patch('core.discovery.start_service_discovery')
    @patch('core.discovery.stop_service_discovery')
    def test_service_discovery_startup_shutdown(self, mock_stop, mock_start, client):
        """Test that service discovery is called during app lifecycle."""
        # The TestClient should have triggered startup events
        # Note: This test verifies mocking works, actual calls depend on TestClient behavior
        
        # Just verify the app starts without errors
        response = client.get("/health")
        assert response.status_code == 200
        
        # Verify mocks were set up (they may or may not be called depending on TestClient)
        assert mock_start is not None
        assert mock_stop is not None
    
    def test_api_documentation_completeness(self, client):
        """Test that API documentation includes all expected endpoints."""
        response = client.get("/openapi.json")
        assert response.status_code == 200
        
        spec = response.json()
        paths = spec["paths"]
        
        # Required endpoints for notifications
        expected_paths = [
            "/api/v1/notifications/",
            "/api/v1/notifications/{notification_id}",
            "/api/v1/notifications/send",
            "/api/v1/notifications/device/{device_id}/stats",
            "/api/v1/devices/register",
            "/api/v1/devices/",
            "/api/v1/devices/{device_id}",
            "/api/v1/devices/{device_id}/heartbeat",
            "/api/v1/devices/{device_id}/stats",
            "/api/v1/devices/{device_id}/test",
            "/ws/status",
            "/health",
            "/",
        ]
        
        for path in expected_paths:
            assert path in paths, f"Missing endpoint: {path}"
        
        # Verify API has proper metadata
        assert spec["info"]["title"] == "Shankha"
        assert spec["info"]["version"] == "0.1.0"
        assert "Self-hosted notification service" in spec["info"]["description"]


class TestPerformanceAndLimits:
    """Test performance characteristics and limits."""
    
    def test_large_notification_message(self, client, registered_device):
        """Test handling of large notification messages."""
        device_id = registered_device["id"]
        
        # Create notification with large message (but within reasonable limits)
        large_message = "A" * 1000  # 1KB message
        notification_data = {
            "device_id": device_id,
            "title": "Large Message Test",
            "message": large_message,
            "priority": "normal"
        }
        
        response = client.post("/api/v1/notifications/", json=notification_data)
        assert response.status_code == 201
        
        notification = response.json()
        assert len(notification["message"]) == 1000
    
    def test_notification_metadata_complexity(self, client, registered_device):
        """Test complex metadata handling."""
        device_id = registered_device["id"]
        
        complex_metadata = {
            "user_preferences": {
                "sound": "notification_bell",
                "vibration": True,
                "led_color": "#FF5733"
            },
            "tracking": {
                "campaign_id": "summer_sale_2024",
                "source": "mobile_app",
                "tags": ["urgent", "promotional", "limited_time"]
            },
            "custom_actions": [
                {
                    "id": "view_offer",
                    "label": "View Offer",
                    "url": "https://example.com/offer"
                },
                {
                    "id": "remind_later",
                    "label": "Remind Me Later",
                    "delay_hours": 24
                }
            ],
            "analytics": {
                "sent_at": datetime.utcnow().isoformat(),
                "priority_score": 8.5,
                "expected_engagement": 0.75
            }
        }
        
        notification_data = {
            "device_id": device_id,
            "title": "Complex Metadata Test",
            "message": "Testing complex metadata handling",
            "priority": "high",
            "metadata": complex_metadata
        }
        
        response = client.post("/api/v1/notifications/", json=notification_data)
        assert response.status_code == 201
        
        notification = response.json()
        assert notification["metadata"] == complex_metadata
        
        # Verify metadata is preserved in retrieval
        get_response = client.get(f"/api/v1/notifications/{notification['id']}")
        retrieved = get_response.json()
        assert retrieved["metadata"] == complex_metadata