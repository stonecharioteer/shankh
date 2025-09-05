"""
Devices API endpoints.
"""

import uuid
from datetime import datetime
from typing import List, Optional

from fastapi import APIRouter, HTTPException, Query, status

from models.device import (
    DeviceCreate,
    DeviceResponse,
    DeviceUpdate,
    DeviceList,
    DeviceHeartbeat,
    DeviceStatus,
)
from models.response import ErrorResponse, SuccessResponse

router = APIRouter(prefix="/devices", tags=["devices"])

# In-memory storage for demo purposes
# TODO: Replace with proper database
devices_storage: dict[str, DeviceResponse] = {}


@router.post("/register", response_model=DeviceResponse, status_code=status.HTTP_201_CREATED)
async def register_device(device: DeviceCreate):
    """Register a new device."""
    try:
        # Check if device with same registration token already exists
        for existing_device in devices_storage.values():
            if existing_device.registration_token == device.registration_token:
                # Update existing device instead of creating duplicate
                existing_device.name = device.name
                existing_device.os_version = device.os_version
                existing_device.app_version = device.app_version
                existing_device.device_model = device.device_model
                existing_device.updated_at = datetime.utcnow()
                existing_device.last_seen = datetime.utcnow()
                existing_device.status = DeviceStatus.ACTIVE
                
                devices_storage[existing_device.id] = existing_device
                return existing_device
        
        # Generate device ID
        device_id = str(uuid.uuid4())
        
        # Create device response
        device_response = DeviceResponse(
            id=device_id,
            name=device.name,
            registration_token=device.registration_token,
            status=DeviceStatus.ACTIVE,
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow(),
            last_seen=datetime.utcnow(),
            os_version=device.os_version,
            app_version=device.app_version,
            device_model=device.device_model,
        )
        
        # Store device
        devices_storage[device_id] = device_response
        
        return device_response
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to register device: {str(e)}"
        )


@router.get("/", response_model=DeviceList)
async def list_devices(
    status: Optional[DeviceStatus] = Query(None, description="Filter by status"),
    name_contains: Optional[str] = Query(None, description="Filter by name contains"),
    page: int = Query(1, ge=1, description="Page number"),
    per_page: int = Query(50, ge=1, le=100, description="Items per page"),
):
    """List all registered devices with optional filtering."""
    # Filter devices
    filtered_devices = list(devices_storage.values())
    
    if status:
        filtered_devices = [d for d in filtered_devices if d.status == status]
    if name_contains:
        filtered_devices = [d for d in filtered_devices if name_contains.lower() in d.name.lower()]
    
    # Sort by last seen (most recent first)
    filtered_devices.sort(key=lambda d: d.last_seen or d.created_at, reverse=True)
    
    # Pagination
    total = len(filtered_devices)
    start_idx = (page - 1) * per_page
    end_idx = start_idx + per_page
    paginated_devices = filtered_devices[start_idx:end_idx]
    
    return DeviceList(
        devices=paginated_devices,
        total=total,
        page=page,
        per_page=per_page,
        has_next=end_idx < total,
        has_prev=page > 1,
    )


@router.get("/{device_id}", response_model=DeviceResponse)
async def get_device(device_id: str):
    """Get a specific device by ID."""
    if device_id not in devices_storage:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Device {device_id} not found"
        )
    
    return devices_storage[device_id]


@router.patch("/{device_id}", response_model=DeviceResponse)
async def update_device(device_id: str, update: DeviceUpdate):
    """Update device information."""
    if device_id not in devices_storage:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Device {device_id} not found"
        )
    
    device = devices_storage[device_id]
    
    # Update fields
    if update.name is not None:
        device.name = update.name
    if update.status is not None:
        device.status = update.status
    if update.os_version is not None:
        device.os_version = update.os_version
    if update.app_version is not None:
        device.app_version = update.app_version
    if update.device_model is not None:
        device.device_model = update.device_model
    
    device.updated_at = datetime.utcnow()
    devices_storage[device_id] = device
    
    return device


@router.delete("/{device_id}", response_model=SuccessResponse)
async def delete_device(device_id: str):
    """Delete a device."""
    if device_id not in devices_storage:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Device {device_id} not found"
        )
    
    del devices_storage[device_id]
    return SuccessResponse(message=f"Device {device_id} deleted successfully")


@router.post("/{device_id}/heartbeat", response_model=SuccessResponse)
async def device_heartbeat(device_id: str, heartbeat: Optional[DeviceHeartbeat] = None):
    """Update device last seen timestamp (heartbeat)."""
    if device_id not in devices_storage:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Device {device_id} not found"
        )
    
    device = devices_storage[device_id]
    device.last_seen = datetime.utcnow()
    device.status = DeviceStatus.ACTIVE
    
    # Update app version if provided in heartbeat
    if heartbeat and heartbeat.app_version:
        device.app_version = heartbeat.app_version
    
    device.updated_at = datetime.utcnow()
    devices_storage[device_id] = device
    
    return SuccessResponse(message="Heartbeat received successfully")


@router.get("/{device_id}/stats")
async def get_device_stats(device_id: str):
    """Get device statistics including notification counts."""
    if device_id not in devices_storage:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Device {device_id} not found"
        )
    
    device = devices_storage[device_id]
    
    # Import here to avoid circular imports
    from api.notifications import notifications_storage
    
    device_notifications = [n for n in notifications_storage.values() if n.device_id == device_id]
    
    total = len(device_notifications)
    delivered = sum(1 for n in device_notifications if n.is_delivered)
    acknowledged = sum(1 for n in device_notifications if n.is_acknowledged)
    pending = total - delivered
    last_notification_at = None
    
    if device_notifications:
        last_notification_at = max(device_notifications, key=lambda n: n.created_at).created_at
    
    return {
        "device_id": device_id,
        "device_name": device.name,
        "device_status": device.status,
        "last_seen": device.last_seen,
        "total_notifications": total,
        "delivered_notifications": delivered,
        "acknowledged_notifications": acknowledged,
        "pending_notifications": pending,
        "last_notification_at": last_notification_at,
        "delivery_success_rate": delivered / total if total > 0 else 0.0,
    }


@router.post("/{device_id}/test", response_model=SuccessResponse)
async def send_test_notification(device_id: str):
    """Send a test notification to a device."""
    if device_id not in devices_storage:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Device {device_id} not found"
        )
    
    # Import here to avoid circular imports
    from api.notifications import create_notification
    from models.notification import NotificationCreate, NotificationPriority
    
    test_notification = NotificationCreate(
        device_id=device_id,
        title="Test Notification",
        message=f"Test message from Shankha server at {datetime.utcnow().isoformat()}",
        priority=NotificationPriority.NORMAL,
        category="test",
    )
    
    await create_notification(test_notification)
    
    return SuccessResponse(message=f"Test notification sent to device {device_id}")