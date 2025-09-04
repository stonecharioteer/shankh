"""
Tests for health and root endpoints.
"""

import pytest
from fastapi import status


def test_health_endpoint(client):
    """Test the health check endpoint."""
    response = client.get("/health")
    
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    
    assert data["status"] == "healthy"
    assert data["service"] == "Shankha"
    assert data["version"] == "0.1.0"


def test_root_endpoint(client):
    """Test the root endpoint with API information."""
    response = client.get("/")
    
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    
    assert data["message"] == "Welcome to Shankha"
    assert data["version"] == "0.1.0"
    assert data["description"] == "Self-hosted notification service for Android phones"
    
    # Check API information structure
    assert "api" in data
    assert data["api"]["version"] == "v1"
    assert data["api"]["base_url"] == "/api/v1"
    assert "endpoints" in data["api"]
    assert "notifications" in data["api"]["endpoints"]
    assert "devices" in data["api"]["endpoints"]
    assert "websocket" in data["api"]["endpoints"]
    
    # Check documentation links
    assert "documentation" in data
    assert data["documentation"]["swagger_ui"] == "/docs"
    assert data["documentation"]["redoc"] == "/redoc"
    assert data["documentation"]["openapi_spec"] == "/openapi.json"


def test_openapi_spec(client):
    """Test that OpenAPI spec is accessible."""
    response = client.get("/openapi.json")
    
    assert response.status_code == status.HTTP_200_OK
    spec = response.json()
    
    assert spec["openapi"] == "3.1.0"
    assert spec["info"]["title"] == "Shankha"
    assert spec["info"]["version"] == "0.1.0"
    assert "paths" in spec
    
    # Check that key endpoints are in the spec
    paths = spec["paths"]
    assert "/health" in paths
    assert "/" in paths
    assert "/api/v1/notifications/" in paths
    assert "/api/v1/devices/" in paths