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
- mDNS service discovery for automatic network detection

## Service Discovery Architecture

### mDNS Implementation
**Technology**: Zeroconf (mDNS) for network service discovery
**Service Type**: `_shankha._tcp.local.`

### Advertise Address Resolution Approaches

#### Chosen Approach: Environment Variable + Auto-Detection
The selected implementation provides flexibility through configuration with intelligent fallbacks:

**Configuration Options**:
1. **Explicit Configuration**: `ADVERTISE_ADDRESS` environment variable
   ```yaml
   environment:
     ADVERTISE_ADDRESS: "192.168.100.150"  # For network deployment
     ADVERTISE_ADDRESS: "127.0.0.1"        # For localhost-only
   ```

2. **Auto-Detection Logic** (when not explicitly configured):
   - **Docker Detection**: Check if running in container (`/.dockerenv`, cgroups)
   - **Host IP Discovery**: Attempt to detect Docker host IP through:
     - Default route gateway analysis (`/proc/net/route`)
     - `host.docker.internal` resolution
     - `ip route show default` parsing
   - **Fallback Strategy**: Use localhost for Docker bridge IPs (172.x.x.x)

**Client Resolution**:
- CLI clients no longer need IP translation logic
- Direct connection to advertised addresses
- Service discovery provides immediately usable URLs

#### Alternative Approaches Considered

1. **Docker Host Networking**
   ```yaml
   services:
     shankha-backend:
       network_mode: host  # Use host network directly
   ```
   - **Pros**: Simple, no IP translation needed
   - **Cons**: Loses Docker network isolation, port conflicts possible
   - **Not Chosen**: Reduces containerization benefits

2. **Client-Side IP Translation** (Previous implementation)
   ```python
   # Client translates discovered IPs
   if ip.startswith("172."):
       return "127.0.0.1"
   ```
   - **Pros**: Works for simple Docker cases
   - **Cons**: Hardcoded assumptions, breaks real network deployments
   - **Not Chosen**: Too restrictive, architectural violation

3. **Multiple Address Advertisement**
   ```python
   # Advertise both container and host IPs
   addresses = [container_ip, host_ip, "127.0.0.1"]
   ```
   - **Pros**: Client can try multiple addresses
   - **Cons**: Complex client logic, potential connection confusion
   - **Not Chosen**: Adds unnecessary complexity

4. **DNS-Based Discovery**
   - **Pros**: More flexible than mDNS
   - **Cons**: Requires DNS server setup, not zero-config
   - **Not Chosen**: Against zero-configuration goals

### Implementation Details

**Backend Service Discovery** (`backend/core/discovery.py`):
```python
class ServiceDiscovery:
    def get_advertise_ip(self) -> str:
        if settings.advertise_address:
            return settings.advertise_address  # Explicit config
        return self._detect_best_advertise_ip()  # Auto-detect
        
    def _detect_best_advertise_ip(self) -> str:
        if self._is_running_in_docker():
            host_ip = self._get_docker_host_ip()
            if host_ip:
                return host_ip  # Use Docker host IP
        return self._get_local_ip()  # Use container/local IP
```

**CLI Service Discovery** (`scripts/shankha_cli/discovery.py`):
```python
# Direct connection to advertised address
service_url = f"http://{service.addresses[0]}:{service.port}"
```

### Usage Scenarios

1. **Local Development** (Docker Compose):
   - Auto-detects Docker host IP or falls back to localhost
   - No configuration required

2. **Network Deployment** (Server on 192.168.x.x):
   ```yaml
   environment:
     ADVERTISE_ADDRESS: "192.168.100.150"
   ```
   - Clients discover and connect directly to network IP

3. **Localhost Only**:
   ```yaml
   environment:
     ADVERTISE_ADDRESS: "127.0.0.1"
   ```
   - Explicit localhost restriction

### Benefits of Chosen Approach
- **Zero Configuration**: Works out-of-the-box for Docker development
- **Network Flexible**: Supports real network deployments via environment variable
- **Architecture Clean**: Backend advertises truth, no client-side guessing
- **Debug Friendly**: Verbose mode shows both discovered and resolved addresses
- **Future Proof**: Easily extensible for new deployment scenarios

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