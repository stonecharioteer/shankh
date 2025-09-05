"""
Service discovery for Shankha CLI.
"""

import asyncio
import socket
from typing import Dict, List, Optional

from zeroconf import Zeroconf
from zeroconf.asyncio import AsyncServiceBrowser, AsyncServiceInfo, AsyncZeroconf

from .models import ShankhaService


class ShankhaServiceDiscovery:
    """Discover Shankha services on the network."""

    SERVICE_TYPE = "_shankha._tcp.local."

    def __init__(self) -> None:
        self.services: List[ShankhaService] = []

    async def discover(self, timeout: float = 5.0) -> List[ShankhaService]:
        """Discover Shankha services on the network."""
        services = []

        class ServiceListener:
            def __init__(self):
                self.found_services = []

            def add_service(self, zeroconf, type_name, name):
                # Store the service name for later async resolution
                self.found_services.append({
                    'name': name,
                    'type_name': type_name
                })

            def update_service(self, zeroconf, type_name, name):
                pass

            def remove_service(self, zeroconf, type_name, name):
                pass

        async_zeroconf = None
        try:
            async_zeroconf = AsyncZeroconf()
            listener = ServiceListener()

            browser = AsyncServiceBrowser(
                async_zeroconf.zeroconf, self.SERVICE_TYPE, listener
            )

            # Wait for discovery
            await asyncio.sleep(timeout)
            await browser.async_cancel()

            # Resolve service details asynchronously
            services = []
            for service_data in listener.found_services:
                try:
                    info = AsyncServiceInfo(
                        service_data['type_name'], service_data['name']
                    )
                    if await info.async_request(async_zeroconf.zeroconf, 3000):
                        # Extract service information
                        addresses = [socket.inet_ntoa(addr) for addr in info.addresses]
                        properties = {
                            k.decode("utf-8"): v.decode("utf-8")
                            for k, v in info.properties.items()
                        }
                        
                        service = ShankhaService(
                            name=service_data['name'].replace(f".{self.SERVICE_TYPE}", ""),
                            addresses=addresses,
                            port=info.port,
                            properties=properties,
                            server_name=info.server,
                        )
                        services.append(service)
                except Exception as e:
                    print(f"Error resolving service {service_data['name']}: {e}")

        except Exception as e:
            print(f"Error during service discovery: {e}")
        finally:
            if async_zeroconf:
                await async_zeroconf.async_close()

        return services

    async def find_primary_service(self, timeout: float = 5.0) -> Optional[ShankhaService]:
        """Find the first available Shankha service."""
        services = await self.discover(timeout)
        return services[0] if services else None

    def get_service_url(self, service: ShankhaService, protocol: str = "http") -> str:
        """Get the service URL for HTTP/WebSocket connections."""
        # Use the resolved primary address that clients can actually connect to
        address = service.primary_address
        return f"{protocol}://{address}:{service.port}"

    def get_websocket_url(self, service: ShankhaService) -> str:
        """Get WebSocket URL for the service."""
        return self.get_service_url(service, "ws")


# Global discovery instance
discovery = ShankhaServiceDiscovery()