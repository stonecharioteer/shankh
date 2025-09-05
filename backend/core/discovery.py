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

    def get_advertise_ip(self) -> str:
        """Get the IP address to advertise for mDNS discovery."""
        # Check if explicitly configured
        if settings.advertise_address:
            logger.info(f"Using configured advertise address: {settings.advertise_address}")
            return settings.advertise_address
        
        # Auto-detect the best IP to advertise
        try:
            detected_ip = self._detect_best_advertise_ip()
            logger.info(f"Auto-detected advertise address: {detected_ip}")
            return detected_ip
        except Exception as e:
            logger.warning(f"Could not auto-detect advertise IP: {e}")
            return "127.0.0.1"
    
    def _detect_best_advertise_ip(self) -> str:
        """Auto-detect the best IP address to advertise."""
        # First, get our container/local IP
        container_ip = self._get_local_ip()
        
        # Check if we're in Docker and try to get host IP
        if self._is_running_in_docker():
            # Try to get the Docker host IP
            host_ip = self._get_docker_host_ip()
            if host_ip and host_ip != container_ip:
                logger.info(f"Detected Docker environment - container IP: {container_ip}, host IP: {host_ip}")
                # For Docker, advertise the host IP so external clients can reach us
                return host_ip
        
        # If we got a Docker bridge IP (172.x.x.x), use localhost instead
        if container_ip.startswith("172."):
            logger.info(f"Container has Docker bridge IP {container_ip}, advertising localhost instead")
            return "127.0.0.1"
        
        # Otherwise use the detected IP directly
        return container_ip
    
    def _get_local_ip(self) -> str:
        """Get the local IP address of this container/machine."""
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
                s.connect(("8.8.8.8", 80))
                return s.getsockname()[0]
        except Exception as e:
            logger.warning(f"Could not determine local IP: {e}")
            return "127.0.0.1"
    
    def _get_docker_host_ip(self) -> Optional[str]:
        """Try to determine the Docker host IP address."""
        try:
            # Method 1: Check Docker gateway (usually host IP)
            with open("/proc/net/route", "r") as f:
                for line in f:
                    fields = line.strip().split()
                    if len(fields) >= 3 and fields[1] == "00000000":  # Default route
                        gateway_hex = fields[2]
                        # Convert hex to IP
                        gateway_ip = socket.inet_ntoa(bytes.fromhex(gateway_hex)[::-1])
                        if not gateway_ip.startswith("127.") and not gateway_ip.startswith("0."):
                            return gateway_ip
            
            # Method 2: Try connecting to host.docker.internal (if available)
            try:
                host_ip = socket.gethostbyname("host.docker.internal")
                if host_ip and not host_ip.startswith("127."):
                    return host_ip
            except socket.gaierror:
                pass
                
            # Method 3: Parse default route gateway
            import subprocess
            result = subprocess.run(
                ["ip", "route", "show", "default"],
                capture_output=True,
                text=True,
                timeout=5
            )
            if result.returncode == 0:
                parts = result.stdout.split()
                if "via" in parts:
                    gateway_idx = parts.index("via") + 1
                    if gateway_idx < len(parts):
                        gateway_ip = parts[gateway_idx]
                        return gateway_ip
                        
        except Exception as e:
            logger.debug(f"Could not detect Docker host IP: {e}")
        
        return None
    
    def _is_running_in_docker(self) -> bool:
        """Check if the service is running inside a Docker container."""
        try:
            # Check for .dockerenv file (created by Docker)
            if os.path.exists("/.dockerenv"):
                return True
            
            # Check cgroup for docker indicators  
            with open("/proc/1/cgroup", "r") as f:
                cgroup_content = f.read()
                return "docker" in cgroup_content or "containerd" in cgroup_content
        except Exception:
            return False

    def create_service_info(self) -> ServiceInfo:
        """Create ServiceInfo for mDNS advertisement."""
        advertise_ip = self.get_advertise_ip()
        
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
            addresses=[socket.inet_aton(advertise_ip)],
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
            
            advertise_ip = self.get_advertise_ip()
            logger.info(
                f"Started advertising Shankha service: "
                f"{self.service_name} at {advertise_ip}:{self.port}"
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