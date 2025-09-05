"""
Notifications API endpoints.
"""

import uuid
from datetime import datetime, timedelta
from typing import List, Optional

from fastapi import APIRouter, HTTPException, Query, status
from pydantic import ValidationError

from models.notification import (
    NotificationCreate,
    NotificationResponse,
    NotificationList,
    NotificationFilter,
    NotificationUpdate,
    NotificationPriority,
)
from models.response import ErrorResponse, SuccessResponse

router = APIRouter(prefix="/notifications", tags=["notifications"])

# In-memory storage for demo purposes
# TODO: Replace with proper database
notifications_storage: dict[str, NotificationResponse] = {}


@router.post("/", response_model=NotificationResponse, status_code=status.HTTP_201_CREATED)
async def create_notification(notification: NotificationCreate):
    """Create a new notification."""
    try:
        # Generate notification ID
        notification_id = str(uuid.uuid4())
        
        # Calculate expiration if TTL is provided
        expires_at = None
        if notification.ttl_hours:
            expires_at = datetime.utcnow() + timedelta(hours=notification.ttl_hours)
        
        # Create notification response
        notification_response = NotificationResponse(
            id=notification_id,
            device_id=notification.device_id,
            title=notification.title,
            message=notification.message,
            priority=notification.priority,
            category=notification.category,
            action_url=notification.action_url,
            metadata=notification.metadata,
            created_at=datetime.utcnow(),
            expires_at=expires_at,
        )
        
        # Store notification
        notifications_storage[notification_id] = notification_response
        
        # TODO: Send to Kafka queue for processing
        
        return notification_response
        
    except ValidationError as e:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Validation error: {e}"
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create notification: {str(e)}"
        )


@router.get("/", response_model=NotificationList)
async def list_notifications(
    device_id: Optional[str] = Query(None, description="Filter by device ID"),
    priority: Optional[NotificationPriority] = Query(None, description="Filter by priority"),
    category: Optional[str] = Query(None, description="Filter by category"),
    is_delivered: Optional[bool] = Query(None, description="Filter by delivery status"),
    is_acknowledged: Optional[bool] = Query(None, description="Filter by acknowledgment status"),
    page: int = Query(1, ge=1, description="Page number"),
    per_page: int = Query(50, ge=1, le=100, description="Items per page"),
):
    """List notifications with optional filtering and pagination."""
    # Filter notifications
    filtered_notifications = list(notifications_storage.values())
    
    if device_id:
        filtered_notifications = [n for n in filtered_notifications if n.device_id == device_id]
    if priority:
        filtered_notifications = [n for n in filtered_notifications if n.priority == priority]
    if category:
        filtered_notifications = [n for n in filtered_notifications if n.category == category]
    if is_delivered is not None:
        filtered_notifications = [n for n in filtered_notifications if n.is_delivered == is_delivered]
    if is_acknowledged is not None:
        filtered_notifications = [n for n in filtered_notifications if n.is_acknowledged == is_acknowledged]
    
    # Sort by creation time (newest first)
    filtered_notifications.sort(key=lambda n: n.created_at, reverse=True)
    
    # Pagination
    total = len(filtered_notifications)
    start_idx = (page - 1) * per_page
    end_idx = start_idx + per_page
    paginated_notifications = filtered_notifications[start_idx:end_idx]
    
    return NotificationList(
        notifications=paginated_notifications,
        total=total,
        page=page,
        per_page=per_page,
        has_next=end_idx < total,
        has_prev=page > 1,
    )


@router.get("/{notification_id}", response_model=NotificationResponse)
async def get_notification(notification_id: str):
    """Get a specific notification by ID."""
    if notification_id not in notifications_storage:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Notification {notification_id} not found"
        )
    
    return notifications_storage[notification_id]


@router.patch("/{notification_id}", response_model=NotificationResponse)
async def update_notification(notification_id: str, update: NotificationUpdate):
    """Update notification status (delivered, acknowledged, etc.)."""
    if notification_id not in notifications_storage:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Notification {notification_id} not found"
        )
    
    notification = notifications_storage[notification_id]
    
    # Update fields
    if update.is_delivered is not None:
        notification.is_delivered = update.is_delivered
    if update.is_acknowledged is not None:
        notification.is_acknowledged = update.is_acknowledged
    if update.delivered_at is not None:
        notification.delivered_at = update.delivered_at
    if update.acknowledged_at is not None:
        notification.acknowledged_at = update.acknowledged_at
    
    notifications_storage[notification_id] = notification
    return notification


@router.delete("/{notification_id}", response_model=SuccessResponse)
async def delete_notification(notification_id: str):
    """Delete a notification."""
    if notification_id not in notifications_storage:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Notification {notification_id} not found"
        )
    
    del notifications_storage[notification_id]
    return SuccessResponse(message=f"Notification {notification_id} deleted successfully")


@router.post("/send", response_model=NotificationResponse, status_code=status.HTTP_201_CREATED)
async def send_notification(notification: NotificationCreate):
    """Send a notification immediately (alias for create that also triggers immediate delivery)."""
    # Create the notification
    created_notification = await create_notification(notification)
    
    # Trigger immediate delivery via WebSocket
    from .websocket import send_notification_via_websocket
    websocket_success = await send_notification_via_websocket(created_notification)
    
    # Mark as delivered based on WebSocket success
    created_notification.is_delivered = websocket_success
    created_notification.delivered_at = datetime.utcnow() if websocket_success else None
    created_notification.delivery_attempts = 1
    
    notifications_storage[created_notification.id] = created_notification
    
    return created_notification


@router.get("/device/{device_id}/stats")
async def get_device_notification_stats(device_id: str):
    """Get notification statistics for a specific device."""
    device_notifications = [n for n in notifications_storage.values() if n.device_id == device_id]
    
    if not device_notifications:
        return {
            "device_id": device_id,
            "total_notifications": 0,
            "delivered_notifications": 0,
            "acknowledged_notifications": 0,
            "pending_notifications": 0,
            "last_notification_at": None,
            "delivery_success_rate": 0.0,
        }
    
    total = len(device_notifications)
    delivered = sum(1 for n in device_notifications if n.is_delivered)
    acknowledged = sum(1 for n in device_notifications if n.is_acknowledged)
    pending = total - delivered
    last_notification = max(device_notifications, key=lambda n: n.created_at)
    
    return {
        "device_id": device_id,
        "total_notifications": total,
        "delivered_notifications": delivered,
        "acknowledged_notifications": acknowledged,
        "pending_notifications": pending,
        "last_notification_at": last_notification.created_at,
        "delivery_success_rate": delivered / total if total > 0 else 0.0,
    }