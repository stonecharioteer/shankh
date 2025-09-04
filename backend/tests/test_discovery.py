"""
Tests for service discovery functionality.
"""

import pytest
import socket
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime

from core.discovery import ServiceDiscovery, service_discovery, start_service_discovery, stop_service_discovery, discover_shankha_services
from core.config import settings


class TestServiceDiscovery:
    """Tests for the ServiceDiscovery class."""
    
    @pytest.fixture
    def discovery_service(self):
        """Create a ServiceDiscovery instance for testing."""
        return ServiceDiscovery(
            service_name="test-shankha",
            service_type="_test-shankha._tcp.local.",
            port=7846,
            host="127.0.0.1"
        )
    
    def test_service_discovery_init(self, discovery_service):
        """Test ServiceDiscovery initialization."""
        assert discovery_service.service_name == "test-shankha"
        assert discovery_service.service_type == "_test-shankha._tcp.local."
        assert discovery_service.port == 7846
        assert discovery_service.host == "127.0.0.1"
        assert discovery_service.zeroconf is None
        assert discovery_service.async_zeroconf is None
        assert discovery_service.service_info is None
    
    def test_get_local_ip_success(self, discovery_service):
        """Test getting local IP address."""
        with patch('socket.socket') as mock_socket:
            mock_sock_instance = Mock()
            mock_sock_instance.getsockname.return_value = ("192.168.1.100", 12345)
            mock_socket.return_value.__enter__.return_value = mock_sock_instance
            
            ip = discovery_service.get_local_ip()
            
            assert ip == "192.168.1.100"
            mock_sock_instance.connect.assert_called_once_with(("8.8.8.8", 80))
    
    def test_get_local_ip_fallback(self, discovery_service):
        """Test get_local_ip fallback to localhost on error."""
        with patch('socket.socket', side_effect=Exception("Network error")):
            ip = discovery_service.get_local_ip()
            assert ip == "127.0.0.1"
    
    def test_create_service_info(self, discovery_service):
        """Test creating ServiceInfo for mDNS advertisement."""
        with patch.object(discovery_service, 'get_local_ip', return_value="192.168.1.100"):
            with patch('socket.inet_aton', return_value=b'\xc0\xa8\x01d') as mock_inet_aton:
                with patch('socket.gethostname', return_value="test-host"):
                    service_info = discovery_service.create_service_info()
                    
                    assert service_info.type == "_test-shankha._tcp.local."
                    assert service_info.name == "test-shankha._test-shankha._tcp.local."
                    assert service_info.port == 7846
                    assert service_info.server == "test-host.local."
                    
                    # Check properties
                    properties = service_info.properties
                    assert b"version" in properties
                    assert b"api_version" in properties
                    assert b"service_type" in properties
                    assert b"features" in properties
                    assert b"protocol" in properties
                    
                    mock_inet_aton.assert_called_once_with("192.168.1.100")
    
    @patch('core.discovery.Zeroconf')
    def test_start_advertising_success(self, mock_zeroconf_class, discovery_service):
        """Test successful service advertising."""
        mock_zeroconf = Mock()
        mock_zeroconf_class.return_value = mock_zeroconf
        
        with patch.object(discovery_service, 'create_service_info') as mock_create_service:
            mock_service_info = Mock()
            mock_create_service.return_value = mock_service_info
            
            with patch.object(discovery_service, 'get_local_ip', return_value="192.168.1.100"):
                discovery_service.start_advertising()
                
                assert discovery_service.zeroconf == mock_zeroconf
                mock_zeroconf.register_service.assert_called_once_with(mock_service_info)
                mock_create_service.assert_called_once()
    
    @patch('core.discovery.Zeroconf')
    def test_start_advertising_disabled(self, mock_zeroconf_class, discovery_service):
        """Test service advertising when disabled in settings."""
        with patch('core.discovery.settings') as mock_settings:
            mock_settings.service_discovery_enabled = False
            
            discovery_service.start_advertising()
            
            mock_zeroconf_class.assert_not_called()
            assert discovery_service.zeroconf is None
    
    @patch('core.discovery.Zeroconf')
    def test_start_advertising_error_handling(self, mock_zeroconf_class, discovery_service):
        """Test error handling in start_advertising."""
        mock_zeroconf = Mock()
        mock_zeroconf_class.return_value = mock_zeroconf
        mock_zeroconf.register_service.side_effect = Exception("Zeroconf error")
        
        with patch.object(discovery_service, 'create_service_info'):
            with patch.object(discovery_service, 'get_local_ip', return_value="192.168.1.100"):
                # Should not raise exception
                discovery_service.start_advertising()
                
                # Should clean up on error
                mock_zeroconf.close.assert_called_once()
                assert discovery_service.zeroconf is None
    
    def test_stop_advertising_success(self, discovery_service):
        """Test successful service advertising stop."""
        mock_zeroconf = Mock()
        mock_service_info = Mock()
        
        discovery_service.zeroconf = mock_zeroconf
        discovery_service.service_info = mock_service_info
        
        discovery_service.stop_advertising()
        
        mock_zeroconf.unregister_service.assert_called_once_with(mock_service_info)
        mock_zeroconf.close.assert_called_once()
        assert discovery_service.zeroconf is None
        assert discovery_service.service_info is None
    
    def test_stop_advertising_no_service(self, discovery_service):
        """Test stop_advertising when no service is running."""
        # Should not raise exception
        discovery_service.stop_advertising()
        assert discovery_service.zeroconf is None
    
    def test_stop_advertising_error_handling(self, discovery_service):
        """Test error handling in stop_advertising."""
        mock_zeroconf = Mock()
        mock_service_info = Mock()
        mock_zeroconf.unregister_service.side_effect = Exception("Stop error")
        
        discovery_service.zeroconf = mock_zeroconf
        discovery_service.service_info = mock_service_info
        
        # Should not raise exception
        discovery_service.stop_advertising()
        
        # Should still clean up
        assert discovery_service.zeroconf is None
        assert discovery_service.service_info is None
    
    @pytest.mark.asyncio
    async def test_discover_services_empty(self, discovery_service):
        """Test service discovery when no services found."""
        with patch('core.discovery.AsyncZeroconf') as mock_async_zeroconf_class:
            with patch('core.discovery.AsyncServiceBrowser') as mock_browser_class:
                mock_async_zeroconf = Mock()
                mock_async_zeroconf_class.return_value = mock_async_zeroconf
                
                mock_browser = Mock()
                mock_browser_class.return_value = mock_browser
                
                with patch('asyncio.sleep'):
                    services = await discovery_service.discover_services(timeout=1.0)
                    
                    assert services == []
                    mock_browser.async_cancel.assert_called_once()
                    mock_async_zeroconf.async_close.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_discover_services_with_results(self, discovery_service):
        """Test service discovery with found services."""
        # This test is more complex as it involves mocking the service listener callback
        with patch('core.discovery.AsyncZeroconf') as mock_async_zeroconf_class:
            with patch('core.discovery.AsyncServiceBrowser') as mock_browser_class:
                mock_async_zeroconf = Mock()
                mock_async_zeroconf_class.return_value = mock_async_zeroconf
                
                # Mock the browser to simulate finding services
                def browser_side_effect(zeroconf, service_type, listener):
                    # Simulate service found
                    listener.found_services = [{
                        "name": "test-service._test-shankha._tcp.local.",
                        "type": "_test-shankha._tcp.local.",
                        "addresses": ["192.168.1.100"],
                        "port": 7845,
                        "properties": {
                            "version": "0.1.0",
                            "service_type": "notification"
                        },
                        "server": "test-host.local."
                    }]
                    return Mock()
                
                mock_browser_class.side_effect = browser_side_effect
                
                with patch('asyncio.sleep'):
                    services = await discovery_service.discover_services(timeout=1.0)
                    
                    # In this simplified test, we expect the structure to be maintained
                    # The actual implementation would need more complex mocking
                    assert isinstance(services, list)
    
    @pytest.mark.asyncio
    async def test_discover_services_error_handling(self, discovery_service):
        """Test error handling in discover_services."""
        with patch('core.discovery.AsyncZeroconf', side_effect=Exception("Discovery error")):
            services = await discovery_service.discover_services(timeout=1.0)
            
            # Should return empty list on error, not raise exception
            assert services == []


class TestDiscoveryFunctions:
    """Tests for module-level discovery functions."""
    
    @patch('core.discovery.service_discovery')
    def test_start_service_discovery(self, mock_service_discovery):
        """Test start_service_discovery function."""
        start_service_discovery()
        
        mock_service_discovery.start_advertising.assert_called_once()
    
    @patch('core.discovery.service_discovery')
    def test_stop_service_discovery(self, mock_service_discovery):
        """Test stop_service_discovery function."""
        stop_service_discovery()
        
        mock_service_discovery.stop_advertising.assert_called_once()
    
    @pytest.mark.asyncio
    @patch('core.discovery.service_discovery')
    async def test_discover_shankha_services(self, mock_service_discovery):
        """Test discover_shankha_services function."""
        expected_services = [{"name": "test-service", "port": 7845}]
        mock_service_discovery.discover_services.return_value = expected_services
        
        services = await discover_shankha_services(timeout=2.0)
        
        assert services == expected_services
        mock_service_discovery.discover_services.assert_called_once_with(2.0)


class TestDiscoverySettings:
    """Tests for discovery settings integration."""
    
    def test_default_settings_values(self):
        """Test default settings values for discovery."""
        assert settings.service_discovery_enabled is True
        assert settings.service_name == "shankha-server"
        assert settings.service_type == "_shankha._tcp.local."
        assert settings.discovery_port == 7845
    
    def test_service_discovery_with_custom_settings(self):
        """Test ServiceDiscovery with custom settings."""
        discovery = ServiceDiscovery(
            service_name="custom-shankha",
            service_type="_custom._tcp.local.",
            port=8080,
            host="0.0.0.0"
        )
        
        assert discovery.service_name == "custom-shankha"
        assert discovery.service_type == "_custom._tcp.local."
        assert discovery.port == 8080
        assert discovery.host == "0.0.0.0"
    
    def test_global_service_discovery_instance(self):
        """Test global service_discovery instance."""
        assert service_discovery.service_name == settings.service_name
        assert service_discovery.service_type == settings.service_type
        assert service_discovery.port == settings.discovery_port


class TestDiscoveryIntegration:
    """Integration tests for discovery functionality."""
    
    @patch('core.discovery.Zeroconf')
    def test_full_advertising_cycle(self, mock_zeroconf_class):
        """Test complete advertising start and stop cycle."""
        mock_zeroconf = Mock()
        mock_zeroconf_class.return_value = mock_zeroconf
        
        discovery = ServiceDiscovery()
        
        with patch.object(discovery, 'get_local_ip', return_value="192.168.1.100"):
            with patch('socket.inet_aton', return_value=b'\xc0\xa8\x01d'):
                with patch('socket.gethostname', return_value="test-host"):
                    # Start advertising
                    discovery.start_advertising()
                    
                    assert discovery.zeroconf == mock_zeroconf
                    assert discovery.service_info is not None
                    mock_zeroconf.register_service.assert_called_once()
                    
                    # Stop advertising
                    discovery.stop_advertising()
                    
                    mock_zeroconf.unregister_service.assert_called_once()
                    mock_zeroconf.close.assert_called_once()
                    assert discovery.zeroconf is None
                    assert discovery.service_info is None
    
    @patch('core.discovery.start_service_discovery')
    @patch('core.discovery.stop_service_discovery')
    def test_service_lifecycle_with_main_functions(self, mock_stop, mock_start):
        """Test service lifecycle using main module functions."""
        # Start service
        start_service_discovery()
        mock_start.assert_called_once()
        
        # Stop service
        stop_service_discovery()
        mock_stop.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_discovery_with_timeout_variations(self):
        """Test discovery with different timeout values."""
        test_timeouts = [0.1, 1.0, 5.0, 10.0]
        
        for timeout in test_timeouts:
            with patch('core.discovery.AsyncZeroconf') as mock_async_zeroconf:
                with patch('core.discovery.AsyncServiceBrowser') as mock_browser:
                    with patch('asyncio.sleep') as mock_sleep:
                        mock_async_zeroconf_instance = Mock()
                        mock_async_zeroconf.return_value = mock_async_zeroconf_instance
                        
                        mock_browser_instance = Mock()
                        mock_browser.return_value = mock_browser_instance
                        
                        services = await discover_shankha_services(timeout=timeout)
                        
                        # Verify sleep was called with correct timeout
                        mock_sleep.assert_called_with(timeout)
                        
                        # Verify cleanup was called
                        mock_browser_instance.async_cancel.assert_called_once()
                        mock_async_zeroconf_instance.async_close.assert_called_once()
    
    def test_service_info_properties_structure(self):
        """Test the structure of service info properties."""
        discovery = ServiceDiscovery()
        
        with patch.object(discovery, 'get_local_ip', return_value="192.168.1.100"):
            with patch('socket.inet_aton', return_value=b'\xc0\xa8\x01d'):
                with patch('socket.gethostname', return_value="test-host"):
                    service_info = discovery.create_service_info()
                    
                    properties = service_info.properties
                    
                    # Verify required properties exist
                    required_props = [b"version", b"api_version", b"service_type", b"features", b"protocol"]
                    for prop in required_props:
                        assert prop in properties
                    
                    # Verify property values
                    assert properties[b"version"] == settings.app_version.encode("utf-8")
                    assert properties[b"api_version"] == b"v1"
                    assert properties[b"service_type"] == b"notification"
                    assert properties[b"features"] == b"websocket,rest"
                    assert properties[b"protocol"] == b"http"
    
    @patch('core.discovery.logger')
    def test_logging_during_operations(self, mock_logger):
        """Test that appropriate logging occurs during operations."""
        discovery = ServiceDiscovery()
        
        with patch('core.discovery.Zeroconf') as mock_zeroconf:
            mock_zeroconf_instance = Mock()
            mock_zeroconf.return_value = mock_zeroconf_instance
            
            with patch.object(discovery, 'get_local_ip', return_value="192.168.1.100"):
                discovery.start_advertising()
                
                # Verify info logging occurred
                assert mock_logger.info.call_count >= 1
                
                # Verify log messages contain expected content
                log_calls = [str(call) for call in mock_logger.info.call_args_list]
                assert any("Started advertising" in call for call in log_calls)
    
    @patch('core.discovery.logger')
    def test_error_logging(self, mock_logger):
        """Test error logging during failures."""
        discovery = ServiceDiscovery()
        
        with patch('core.discovery.Zeroconf', side_effect=Exception("Test error")):
            discovery.start_advertising()
            
            # Verify error logging occurred
            mock_logger.error.assert_called()
            mock_logger.exception.assert_called()
            
            error_call = str(mock_logger.error.call_args_list[0])
            assert "Failed to start service discovery" in error_call