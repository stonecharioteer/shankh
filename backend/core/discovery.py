"""
Network service discovery using mDNS for Shankha.
"""

import asyncio
import logging
import os
import socket
from typing import Dict, List, Optional

from zeroconf import ServiceInfo, Zeroconf
from zeroconf.asyncio import AsyncServiceBrowser, AsyncServiceInfo, AsyncZeroconf

from .config import settings

logger = logging.getLogger(__name__)


class ServiceDiscovery:
    """mDNS service discovery manager for Shankha."""

    def __init__(
        self,
        service_name: str = settings.service_name,
        service_type: str = settings.service_type,
        port: int = settings.discovery_port,
        host: str = settings.host,
    ) -> None:
        self.service_name = service_name
        self.service_type = service_type
        self.port = port
        self.host = host
        self.zeroconf: Optional[Zeroconf] = None
        self.async_zeroconf: Optional[AsyncZeroconf] = None
        self.service_info: Optional[ServiceInfo] = None

    def get_local_ip(self) -> str:
        """Get the local IP address for mDNS advertisement."""
        try:
            # Connect to a remote address to determine the local IP
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
                s.connect(("8.8.8.8", 80))
                return s.getsockname()[0]
        except Exception as e:
            logger.warning(f"Could not determine local IP: {e}")
            # Fallback to localhost if unable to determine IP
            return "127.0.0.1"

    def create_service_info(self) -> ServiceInfo:
        """Create ServiceInfo for mDNS advertisement."""
        local_ip = self.get_local_ip()
        
        # Service properties (TXT records)
        properties = {
            "version": settings.app_version.encode("utf-8"),
            "api_version": "v1".encode("utf-8"),
            "service_type": "notification".encode("utf-8"),
            "features": "websocket,rest".encode("utf-8"),
            "protocol": "http".encode("utf-8"),
        }

        self.service_info = ServiceInfo(
            self.service_type,
            f"{self.service_name}.{self.service_type}",
            addresses=[socket.inet_aton(local_ip)],
            port=self.port,
            properties=properties,
            server=f"{socket.gethostname()}.local.",
        )
        return self.service_info

    def start_advertising(self) -> None:
        """Start advertising the Shankha service via mDNS."""
        if not settings.service_discovery_enabled:
            logger.info("Service discovery is disabled")
            return

        try:
            self.zeroconf = Zeroconf()
            service_info = self.create_service_info()
            self.zeroconf.register_service(service_info)
            
            local_ip = self.get_local_ip()
            logger.info(
                f"Started advertising Shankha service: "
                f"{self.service_name} at {local_ip}:{self.port}"
            )
            logger.info(f"Service type: {self.service_type}")
        except Exception as e:
            logger.error(f"Failed to start service discovery: {e}")
            logger.exception("Service discovery exception details:")
            if self.zeroconf:
                self.zeroconf.close()
                self.zeroconf = None

    def stop_advertising(self) -> None:
        """Stop advertising the service."""
        if self.zeroconf and self.service_info:
            try:
                self.zeroconf.unregister_service(self.service_info)
                self.zeroconf.close()
                logger.info("Stopped advertising Shankha service")
            except Exception as e:
                logger.error(f"Error stopping service discovery: {e}")
            finally:
                self.zeroconf = None
                self.service_info = None

    async def discover_services(self, timeout: float = 5.0) -> List[Dict[str, str]]:
        """Discover other Shankha services on the network."""
        services = []
        
        class ServiceListener:
            def __init__(self):
                self.found_services = []
                
            def add_service(self, zeroconf, type_name, name):
                info = zeroconf.get_service_info(type_name, name)
                if info:
                    service_data = {
                        "name": name,
                        "type": type_name,
                        "addresses": [socket.inet_ntoa(addr) for addr in info.addresses],
                        "port": info.port,
                        "properties": {
                            k.decode("utf-8"): v.decode("utf-8") 
                            for k, v in info.properties.items()
                        },
                        "server": info.server,
                    }
                    self.found_services.append(service_data)
                    
            def update_service(self, zeroconf, type_name, name):
                pass
                
            def remove_service(self, zeroconf, type_name, name):
                pass

        try:
            self.async_zeroconf = AsyncZeroconf()
            listener = ServiceListener()
            
            browser = AsyncServiceBrowser(
                self.async_zeroconf.zeroconf, 
                self.service_type,
                listener
            )
            
            # Wait for discovery timeout
            await asyncio.sleep(timeout)
            
            await browser.async_cancel()
            services = listener.found_services
            
            logger.info(f"Discovered {len(services)} Shankha services")
            for service in services:
                logger.info(f"  - {service['name']} at {service['addresses']}:{service['port']}")
                
        except Exception as e:
            logger.error(f"Error during service discovery: {e}")
        finally:
            if self.async_zeroconf:
                await self.async_zeroconf.async_close()
                self.async_zeroconf = None
                
        return services


# Global service discovery instance
service_discovery = ServiceDiscovery()


def start_service_discovery() -> None:
    """Start the service discovery advertising."""
    service_discovery.start_advertising()


def stop_service_discovery() -> None:
    """Stop the service discovery advertising."""
    service_discovery.stop_advertising()


async def discover_shankha_services(timeout: float = 5.0) -> List[Dict[str, str]]:
    """Discover Shankha services on the network."""
    return await service_discovery.discover_services(timeout)