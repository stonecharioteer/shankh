# Shankha Architecture

## Overview
Self-hosted notification service for Android phones with local network deployment capability.

## Core Requirements

### Functional Requirements
- **Notification Ingestion**: REST API to receive notifications via POST requests
- **Message Queuing**: Persistent queue system for reliable notification delivery
- **Android Client**: Mobile app to receive and display notifications
- **Server Discovery**: Android app can configure server endpoint
- **Local Network Hosting**: Containerized deployment within home/office network
- **Future Authentication**: Extensible design for auth integration

### Non-Functional Requirements
- **Reliability**: Message persistence and delivery guarantees
- **Scalability**: Handle multiple Android devices per server
- **Low Latency**: Real-time notification delivery
- **Simplicity**: Easy setup and maintenance
- **Extensibility**: Modular design for future features

## High-Level Architecture

```
┌─────────────────┐    HTTP POST    ┌─────────────────┐
│   External      │ ──────────────> │   FastAPI       │
│   Services/     │                 │   Backend       │
│   Scripts       │                 │                 │
└─────────────────┘                 └─────────────────┘
                                            │
                                            ▼
                                    ┌─────────────────┐
                                    │   Message       │
                                    │   Queue         │
                                    │   (Redis/Kafka) │
                                    └─────────────────┘
                                            │
                                            ▼
┌─────────────────┐    WebSocket/SSE ┌─────────────────┐
│   Android App   │ <─────────────── │   Notification  │
│   Device 1      │                 │   Dispatcher    │
└─────────────────┘                 └─────────────────┘
┌─────────────────┐                         │
│   Android App   │ <───────────────────────┘
│   Device 2      │
└─────────────────┘
```

## Component Details

### Backend Server (FastAPI + Python)
**Location**: `backend/`
**Technology Stack**: 
- FastAPI with typed Python
- Pydantic for data validation
- Redis for message queuing (simpler than Kafka for this use case)
- SQLite for device registration and notification history
- Docker for containerization

**Core Modules**:
- **API Layer** (`api/`): REST endpoints for notification ingestion
- **Queue Manager** (`queue/`): Redis-based message queuing
- **Device Registry** (`devices/`): Device management and registration
- **Notification Dispatcher** (`dispatcher/`): Real-time delivery via WebSocket/SSE
- **Models** (`models/`): Pydantic data models
- **Database** (`db/`): SQLite with SQLAlchemy

**Key Endpoints**:
- `POST /notifications` - Submit new notification
- `GET /notifications/{device_id}` - Retrieve notifications for device
- `POST /devices/register` - Register new Android device
- `WS /notifications/stream/{device_id}` - WebSocket for real-time updates

### Message Queue System
**Technology**: Redis (with Redis Streams for message queuing)
**Purpose**: 
- Persistent notification storage
- Delivery acknowledgment tracking
- Failed delivery retry mechanism
- Message ordering guarantees

**Queue Structure**:
- One stream per device: `notifications:{device_id}`
- Consumer groups for delivery tracking
- TTL for automatic cleanup of old messages

### Android Application
**Location**: `app/`
**Technology Stack**: 
- Kotlin with Android SDK
- Retrofit for HTTP client
- WebSocket client for real-time updates
- Room database for local storage
- WorkManager for background processing

**Core Components**:
- **Network Layer**: HTTP client and WebSocket connection
- **Notification Manager**: Display system notifications
- **Device Registration**: Auto-registration with server
- **Settings UI**: Server configuration and preferences
- **Background Service**: Maintain connection and handle notifications

### Deployment & Infrastructure
**Containerization**: Docker Compose setup
**Components**:
- FastAPI backend container
- Redis container
- Reverse proxy (nginx) for HTTPS termination
- Volume mounts for persistent data

**Network Architecture**:
- Internal Docker network for backend services
- Exposed port for API access from LAN
- mDNS/Avahi for service discovery (optional)

## Data Models

### Notification
```python
class Notification:
    id: str
    device_id: str
    title: str
    message: str
    priority: NotificationPriority
    created_at: datetime
    delivered_at: Optional[datetime]
    acknowledged_at: Optional[datetime]
    metadata: Dict[str, Any]
```

### Device
```python
class Device:
    id: str
    name: str
    registration_token: str
    last_seen: datetime
    is_active: bool
    settings: DeviceSettings
```

## Security Considerations (Future)
- JWT-based authentication
- API key management
- Device certificate pinning
- HTTPS enforcement
- Rate limiting per client

## Scalability Considerations
- Redis clustering for high availability
- Database sharding by device_id
- Load balancing multiple backend instances
- Horizontal scaling of notification dispatchers

## Development Phases

### Phase 1: Core Backend
- FastAPI server with notification ingestion
- Redis integration for queuing
- Basic device registration
- SQLite database setup

### Phase 2: Real-time Delivery
- WebSocket implementation
- Notification dispatcher service
- Delivery acknowledgment system

### Phase 3: Android Client
- Basic Android app structure
- Server configuration UI
- Notification reception and display
- Background service implementation

### Phase 4: Enhancement
- Docker containerization
- Retry mechanisms
- Notification history
- Settings and preferences

### Phase 5: Production Ready
- Authentication system
- HTTPS setup
- Monitoring and logging
- Performance optimization