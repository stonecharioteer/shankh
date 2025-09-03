"""
HTTP client for Shankha API.
"""

import asyncio
from typing import List, Optional

import httpx
from rich.console import Console

from .discovery import discovery
from .models import APIResponse, DeviceRegistration, NotificationRequest, NotificationResponse

console = Console()


class ShankhaClient:
    """HTTP client for Shankha API."""

    def __init__(self, base_url: Optional[str] = None) -> None:
        self.base_url = base_url
        self.client: Optional[httpx.AsyncClient] = None

    async def __aenter__(self):
        """Async context manager entry."""
        if not self.base_url:
            # Auto-discover service
            service = await discovery.find_primary_service()
            if not service:
                raise RuntimeError("No Shankha service found on network")
            self.base_url = discovery.get_service_url(service)
            console.print(f"[green]Found Shankha service at {self.base_url}[/green]")

        self.client = httpx.AsyncClient(base_url=self.base_url, timeout=30.0)
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit."""
        if self.client:
            await self.client.aclose()

    async def health_check(self) -> dict:
        """Check server health."""
        response = await self.client.get("/health")
        response.raise_for_status()
        return response.json()

    async def register_device(self, device: DeviceRegistration) -> dict:
        """Register a new device."""
        response = await self.client.post("/devices/register", json=device.model_dump())
        response.raise_for_status()
        return response.json()

    async def send_notification(self, notification: NotificationRequest) -> NotificationResponse:
        """Send a notification."""
        response = await self.client.post("/notifications", json=notification.model_dump())
        response.raise_for_status()
        
        data = response.json()
        if data.get("success"):
            return NotificationResponse(**data["data"])
        else:
            raise RuntimeError(f"Failed to send notification: {data.get('message')}")

    async def get_notifications(
        self, device_id: str, limit: int = 50, page: int = 1
    ) -> List[NotificationResponse]:
        """Get notifications for a device."""
        params = {"device_id": device_id, "per_page": limit, "page": page}
        response = await self.client.get("/notifications", params=params)
        response.raise_for_status()
        
        data = response.json()
        if data.get("success"):
            return [NotificationResponse(**item) for item in data["data"]["notifications"]]
        return []

    async def acknowledge_notification(self, notification_id: str) -> bool:
        """Acknowledge a notification as received."""
        response = await self.client.post(f"/notifications/{notification_id}/ack")
        response.raise_for_status()
        
        data = response.json()
        return data.get("success", False)

    async def get_device_info(self, device_id: str) -> Optional[dict]:
        """Get device information."""
        try:
            response = await self.client.get(f"/devices/{device_id}")
            response.raise_for_status()
            
            data = response.json()
            return data.get("data") if data.get("success") else None
        except httpx.HTTPStatusError as e:
            if e.response.status_code == 404:
                return None
            raise


def create_client(server_url: Optional[str] = None) -> ShankhaClient:
    """Create a Shankha client instance."""
    return ShankhaClient(server_url)