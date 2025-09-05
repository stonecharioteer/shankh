"""
WebSocket endpoints for real-time notifications.
"""

import json
import logging
from datetime import datetime
from typing import Dict, List

from fastapi import APIRouter, WebSocket, WebSocketDisconnect, WebSocketException, status

logger = logging.getLogger(__name__)

router = APIRouter(tags=["websocket"])

# Connection manager to handle WebSocket connections
class ConnectionManager:
    """Manage WebSocket connections for real-time notifications."""
    
    def __init__(self):
        # Maps device_id to list of WebSocket connections
        self.active_connections: Dict[str, List[WebSocket]] = {}
    
    async def connect(self, websocket: WebSocket, device_id: str):
        """Accept a WebSocket connection for a device."""
        await websocket.accept()
        
        if device_id not in self.active_connections:
            self.active_connections[device_id] = []
        
        self.active_connections[device_id].append(websocket)
        logger.info(f"Device {device_id} connected via WebSocket")
    
    def disconnect(self, websocket: WebSocket, device_id: str):
        """Remove a WebSocket connection."""
        if device_id in self.active_connections:
            if websocket in self.active_connections[device_id]:
                self.active_connections[device_id].remove(websocket)
            
            # Clean up empty lists
            if not self.active_connections[device_id]:
                del self.active_connections[device_id]
        
        logger.info(f"Device {device_id} disconnected from WebSocket")
    
    async def send_personal_message(self, message: dict, device_id: str):
        """Send a message to all connections for a specific device."""
        if device_id not in self.active_connections:
            return False
        
        disconnected_connections = []
        message_json = json.dumps(message)
        
        for connection in self.active_connections[device_id]:
            try:
                await connection.send_text(message_json)
            except Exception as e:
                logger.error(f"Error sending message to {device_id}: {e}")
                disconnected_connections.append(connection)
        
        # Clean up failed connections
        for connection in disconnected_connections:
            self.disconnect(connection, device_id)
        
        return len(self.active_connections.get(device_id, [])) > 0
    
    async def broadcast(self, message: dict):
        """Broadcast message to all connected devices."""
        message_json = json.dumps(message)
        disconnected_connections = []
        
        for device_id, connections in self.active_connections.items():
            for connection in connections:
                try:
                    await connection.send_text(message_json)
                except Exception as e:
                    logger.error(f"Error broadcasting to {device_id}: {e}")
                    disconnected_connections.append((connection, device_id))
        
        # Clean up failed connections
        for connection, device_id in disconnected_connections:
            self.disconnect(connection, device_id)
    
    def get_connected_devices(self) -> List[str]:
        """Get list of device IDs with active connections."""
        return list(self.active_connections.keys())
    
    def is_device_connected(self, device_id: str) -> bool:
        """Check if a device has active connections."""
        return device_id in self.active_connections and len(self.active_connections[device_id]) > 0


# Global connection manager instance
manager = ConnectionManager()


@router.websocket("/ws/{device_id}")
async def websocket_endpoint(websocket: WebSocket, device_id: str):
    """WebSocket endpoint for device notifications."""
    await manager.connect(websocket, device_id)
    
    try:
        # Send welcome message
        await websocket.send_text(json.dumps({
            "type": "connection",
            "status": "connected",
            "device_id": device_id,
            "timestamp": datetime.utcnow().isoformat(),
            "message": "Connected to Shankha notification service"
        }))
        
        # Send periodic heartbeat and listen for messages
        while True:
            try:
                # Wait for messages from client with timeout
                data = await websocket.receive_text()
                message = json.loads(data)
                
                # Handle different message types
                if message.get("type") == "ping":
                    await websocket.send_text(json.dumps({
                        "type": "pong",
                        "timestamp": datetime.utcnow().isoformat()
                    }))
                
                elif message.get("type") == "ack":
                    # Handle notification acknowledgment
                    notification_id = message.get("notification_id")
                    if notification_id:
                        # Update notification as acknowledged
                        from api.notifications import notifications_storage
                        if notification_id in notifications_storage:
                            notification = notifications_storage[notification_id]
                            notification.is_acknowledged = True
                            notification.acknowledged_at = datetime.utcnow()
                            notifications_storage[notification_id] = notification
                            
                            await websocket.send_text(json.dumps({
                                "type": "ack_received",
                                "notification_id": notification_id,
                                "timestamp": datetime.utcnow().isoformat()
                            }))
                
                elif message.get("type") == "status":
                    # Send status update
                    await websocket.send_text(json.dumps({
                        "type": "status",
                        "device_id": device_id,
                        "connected": True,
                        "connected_devices": manager.get_connected_devices(),
                        "timestamp": datetime.utcnow().isoformat()
                    }))
                
            except WebSocketDisconnect:
                break
            except json.JSONDecodeError:
                await websocket.send_text(json.dumps({
                    "type": "error",
                    "message": "Invalid JSON format",
                    "timestamp": datetime.utcnow().isoformat()
                }))
            except Exception as e:
                logger.error(f"Error handling WebSocket message: {e}")
                await websocket.send_text(json.dumps({
                    "type": "error",
                    "message": "Internal server error",
                    "timestamp": datetime.utcnow().isoformat()
                }))
    
    except WebSocketDisconnect:
        pass
    except Exception as e:
        logger.error(f"WebSocket error for device {device_id}: {e}")
    finally:
        manager.disconnect(websocket, device_id)


@router.get("/ws/status")
async def websocket_status():
    """Get WebSocket connection status."""
    return {
        "connected_devices": manager.get_connected_devices(),
        "total_connections": sum(len(conns) for conns in manager.active_connections.values()),
        "timestamp": datetime.utcnow().isoformat()
    }


# Function to send notifications via WebSocket (called from notifications API)
async def send_notification_via_websocket(notification):
    """Send notification to device via WebSocket if connected."""
    success = await manager.send_personal_message({
        "type": "notification",
        "data": {
            "notification_id": notification.id,
            "title": notification.title,
            "message": notification.message,
            "priority": notification.priority.value if hasattr(notification.priority, 'value') else notification.priority,
            "category": notification.category,
            "action_url": notification.action_url,
            "metadata": notification.metadata,
            "created_at": notification.created_at.isoformat(),
            "expires_at": notification.expires_at.isoformat() if notification.expires_at else None,
        },
        "timestamp": datetime.utcnow().isoformat()
    }, notification.device_id)
    
    return success


# Function to broadcast system messages
async def broadcast_system_message(message: str, message_type: str = "system"):
    """Broadcast a system message to all connected devices."""
    await manager.broadcast({
        "type": message_type,
        "message": message,
        "timestamp": datetime.utcnow().isoformat()
    })