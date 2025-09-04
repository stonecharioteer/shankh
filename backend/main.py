"""
Main FastAPI application for Shankha backend.
"""

import threading
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from core.config import settings
from core.discovery import start_service_discovery, stop_service_discovery
from api.notifications import router as notifications_router
from api.devices import router as devices_router
from api.websocket import router as websocket_router

# Create FastAPI app
app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="Self-hosted notification service for Android phones",
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API routers
app.include_router(notifications_router, prefix="/api/v1")
app.include_router(devices_router, prefix="/api/v1")
app.include_router(websocket_router)


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "service": settings.app_name,
        "version": settings.app_version,
    }


@app.get("/")
async def root():
    """Root endpoint with API information."""
    return {
        "message": f"Welcome to {settings.app_name}",
        "version": settings.app_version,
        "description": "Self-hosted notification service for Android phones",
        "api": {
            "version": "v1",
            "base_url": "/api/v1",
            "endpoints": {
                "notifications": "/api/v1/notifications",
                "devices": "/api/v1/devices",
                "websocket": "/ws/{device_id}",
            }
        },
        "documentation": {
            "swagger_ui": "/docs",
            "redoc": "/redoc",
            "openapi_spec": "/openapi.json"
        },
        "health": "/health",
    }


# Initialize services on startup
def _safe_start_service_discovery():
    """Wrapper to safely start service discovery with error handling."""
    try:
        print("Attempting to start service discovery...")
        start_service_discovery()
        print("Service discovery started successfully")
    except Exception as e:
        print(f"Service discovery failed: {e}")
        import traceback
        traceback.print_exc()

@app.on_event("startup")
async def startup_event():
    """Initialize services when application starts."""
    # TODO: Initialize database
    # TODO: Initialize Kafka
    # Start service discovery in a separate thread to avoid blocking startup
    print("Starting service discovery thread...")
    discovery_thread = threading.Thread(target=_safe_start_service_discovery, daemon=True)
    discovery_thread.start()
    print("Service discovery thread started")


@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup when application shuts down."""
    # TODO: Close database connections
    # TODO: Close Kafka connections
    stop_service_discovery()


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug,
    )