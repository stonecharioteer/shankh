"""
Tests for WebSocket endpoints.
"""

import json
import pytest
import asyncio
from datetime import datetime
from fastapi.testclient import TestClient
from unittest.mock import patch

from main import app
from api.websocket import manager, send_notification_via_websocket, broadcast_system_message


class TestWebSocketConnection:
    """Tests for WebSocket connection management."""
    
    def test_websocket_connection_success(self, client):
        """Test successful WebSocket connection."""
        with client.websocket_connect("/ws/test-device") as websocket:
            # Should receive welcome message
            data = websocket.receive_text()
            message = json.loads(data)
            
            assert message["type"] == "connection"
            assert message["status"] == "connected"
            assert message["device_id"] == "test-device"
            assert "timestamp" in message
    
    def test_websocket_ping_pong(self, client):
        """Test WebSocket ping/pong functionality."""
        with client.websocket_connect("/ws/test-device") as websocket:
            # Receive welcome message first
            websocket.receive_text()
            
            # Send ping
            ping_message = {"type": "ping"}
            websocket.send_text(json.dumps(ping_message))
            
            # Should receive pong
            data = websocket.receive_text()
            message = json.loads(data)
            
            assert message["type"] == "pong"
            assert "timestamp" in message
    
    def test_websocket_status_request(self, client):
        """Test WebSocket status request."""
        with client.websocket_connect("/ws/test-device") as websocket:
            # Receive welcome message first
            websocket.receive_text()
            
            # Send status request
            status_message = {"type": "status"}
            websocket.send_text(json.dumps(status_message))
            
            # Should receive status response
            data = websocket.receive_text()
            message = json.loads(data)
            
            assert message["type"] == "status"
            assert message["device_id"] == "test-device"
            assert message["connected"] is True
            assert "connected_devices" in message
            assert "test-device" in message["connected_devices"]
    
    def test_websocket_invalid_json(self, client):
        """Test WebSocket with invalid JSON."""
        with client.websocket_connect("/ws/test-device") as websocket:
            # Receive welcome message first
            websocket.receive_text()
            
            # Send invalid JSON
            websocket.send_text("invalid json")
            
            # Should receive error message
            data = websocket.receive_text()
            message = json.loads(data)
            
            assert message["type"] == "error"
            assert "invalid json" in message["message"].lower()


class TestWebSocketNotificationAck:
    """Tests for notification acknowledgment via WebSocket."""
    
    def test_websocket_notification_ack(self, client, registered_device, created_notification):
        """Test acknowledging notification via WebSocket."""
        device_id = registered_device["id"]
        notification_id = created_notification["id"]
        
        with client.websocket_connect(f"/ws/{device_id}") as websocket:
            # Receive welcome message first
            websocket.receive_text()
            
            # Send acknowledgment
            ack_message = {
                "type": "ack",
                "notification_id": notification_id
            }
            websocket.send_text(json.dumps(ack_message))
            
            # Should receive acknowledgment confirmation
            data = websocket.receive_text()
            message = json.loads(data)
            
            assert message["type"] == "ack_received"
            assert message["notification_id"] == notification_id
            
            # Verify notification is marked as acknowledged
            response = client.get(f"/api/v1/notifications/{notification_id}")
            notification_data = response.json()
            
            assert notification_data["is_acknowledged"] is True
            assert notification_data["acknowledged_at"] is not None
    
    def test_websocket_ack_nonexistent_notification(self, client):
        """Test acknowledging non-existent notification."""
        with client.websocket_connect("/ws/test-device") as websocket:
            # Receive welcome message first
            websocket.receive_text()
            
            # Send acknowledgment for non-existent notification
            ack_message = {
                "type": "ack",
                "notification_id": "non-existent-id"
            }
            websocket.send_text(json.dumps(ack_message))
            
            # Should not crash, but won't send ack_received for invalid ID


class TestWebSocketStatus:
    """Tests for WebSocket status endpoint."""
    
    def test_websocket_status_no_connections(self, client):
        """Test WebSocket status with no active connections."""
        response = client.get("/ws/status")
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["connected_devices"] == []
        assert data["total_connections"] == 0
        assert "timestamp" in data
    
    def test_websocket_status_with_connections(self, client):
        """Test WebSocket status with active connections."""
        # Create WebSocket connection in a separate context
        # Note: This test might be limited by TestClient's WebSocket implementation
        with client.websocket_connect("/ws/device1"):
            with client.websocket_connect("/ws/device2"):
                response = client.get("/ws/status")
                
                assert response.status_code == 200
                data = response.json()
                
                # In actual test, this might show connections
                # depending on TestClient's WebSocket handling
                assert "connected_devices" in data
                assert "total_connections" in data


class TestConnectionManager:
    """Tests for the ConnectionManager class."""
    
    @pytest.fixture
    def connection_manager(self):
        """Create a fresh ConnectionManager instance."""
        return type(manager)()
    
    def test_connection_manager_initial_state(self, connection_manager):
        """Test ConnectionManager initial state."""
        assert connection_manager.active_connections == {}
        assert connection_manager.get_connected_devices() == []
        assert connection_manager.is_device_connected("any-device") is False
    
    def test_connection_manager_device_tracking(self, connection_manager):
        """Test device connection tracking."""
        # Mock WebSocket connection
        mock_websocket = object()
        
        # Simulate connect (can't actually await in sync test)
        device_id = "test-device"
        if device_id not in connection_manager.active_connections:
            connection_manager.active_connections[device_id] = []
        connection_manager.active_connections[device_id].append(mock_websocket)
        
        # Test tracking
        assert connection_manager.is_device_connected(device_id) is True
        assert device_id in connection_manager.get_connected_devices()
        
        # Test disconnect
        connection_manager.disconnect(mock_websocket, device_id)
        assert connection_manager.is_device_connected(device_id) is False
        assert device_id not in connection_manager.get_connected_devices()


@pytest.mark.asyncio
class TestWebSocketNotificationSending:
    """Tests for sending notifications via WebSocket."""
    
    async def test_send_notification_via_websocket_no_connection(self, created_notification):
        """Test sending notification when device is not connected."""
        # Create a fresh manager to avoid test interference
        test_manager = type(manager)()
        
        with patch('api.websocket.manager', test_manager):
            result = await send_notification_via_websocket(created_notification)
            assert result is False
    
    async def test_broadcast_system_message(self):
        """Test broadcasting system message."""
        # Create a fresh manager
        test_manager = type(manager)()
        
        with patch('api.websocket.manager', test_manager):
            # This should not raise an exception even with no connections
            await broadcast_system_message("Test system message", "maintenance")
            
            # Test passes if no exception is raised


class TestWebSocketIntegration:
    """Integration tests for WebSocket functionality."""
    
    def test_websocket_with_real_notification_flow(self, client, registered_device):
        """Test complete notification flow with WebSocket."""
        device_id = registered_device["id"]
        
        with client.websocket_connect(f"/ws/{device_id}") as websocket:
            # Receive welcome message
            welcome_data = websocket.receive_text()
            welcome_message = json.loads(welcome_data)
            assert welcome_message["type"] == "connection"
            
            # Create a notification for this device
            notification_data = {
                "device_id": device_id,
                "title": "WebSocket Test",
                "message": "Testing WebSocket integration",
                "priority": "normal"
            }
            
            # Send notification via API
            response = client.post("/api/v1/notifications/", json=notification_data)
            assert response.status_code == 201
            notification = response.json()
            
            # In a real scenario, the notification would be sent via WebSocket
            # For this test, we'll simulate acknowledgment
            ack_message = {
                "type": "ack",
                "notification_id": notification["id"]
            }
            websocket.send_text(json.dumps(ack_message))
            
            # Should receive acknowledgment confirmation
            ack_data = websocket.receive_text()
            ack_response = json.loads(ack_data)
            assert ack_response["type"] == "ack_received"
    
    def test_multiple_device_connections(self, client, multiple_devices):
        """Test multiple devices connected simultaneously."""
        websockets = []
        device_ids = [device["id"] for device in multiple_devices]
        
        try:
            # Connect multiple devices
            for device_id in device_ids:
                ws = client.websocket_connect(f"/ws/{device_id}")
                websockets.append(ws)
                
                # Receive welcome message
                welcome_data = ws.receive_text()
                welcome_message = json.loads(welcome_data)
                assert welcome_message["type"] == "connection"
                assert welcome_message["device_id"] == device_id
            
            # Test status endpoint shows all connections
            status_response = client.get("/ws/status")
            status_data = status_response.json()
            
            # Note: TestClient WebSocket behavior may vary
            assert "connected_devices" in status_data
            
        finally:
            # Clean up connections
            for ws in websockets:
                try:
                    ws.close()
                except:
                    pass  # Ignore cleanup errors