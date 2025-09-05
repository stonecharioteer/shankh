# Shankha Development TODO

## Phase 1: Core Backend Development

### Backend Infrastructure
- [ ] Set up FastAPI project structure in `backend/`
- [ ] Configure uv dependencies (FastAPI, Redis, SQLAlchemy, Pydantic)
- [ ] Create basic FastAPI app with health check endpoint
- [ ] Set up Redis connection and configuration
- [ ] Design and implement database models (SQLite with SQLAlchemy)

### API Development
- [ ] Implement notification ingestion endpoint (`POST /notifications`)
- [ ] Create device registration endpoint (`POST /devices/register`)
- [ ] Build notification retrieval endpoint (`GET /notifications/{device_id}`)
- [ ] Add basic validation using Pydantic models
- [ ] Implement Redis queue integration for message persistence

### Data Models
- [ ] Create Notification model with proper typing
- [ ] Create Device model for registration tracking
- [ ] Set up database migrations and initialization
- [ ] Add proper indexing for performance

## Phase 2: Real-time Communication

### WebSocket Implementation
- [ ] Set up WebSocket endpoint for real-time notifications
- [ ] Implement notification dispatcher service
- [ ] Add connection management for multiple devices
- [ ] Create delivery acknowledgment system

### Queue Management
- [ ] Implement Redis Streams for message queuing
- [ ] Add retry mechanism for failed deliveries
- [ ] Create consumer groups for delivery tracking
- [ ] Implement message TTL and cleanup

## Phase 3: Android Application

### Project Setup
- [ ] Create Android project structure in `app/`
- [ ] Set up Kotlin with modern Android architecture
- [ ] Configure dependencies (Retrofit, Room, WorkManager)
- [ ] Set up basic project structure with MVVM

### Core Features
- [ ] Implement server configuration UI
- [ ] Create device registration with server
- [ ] Build WebSocket client for real-time updates
- [ ] Add notification display and management
- [ ] Implement background service for persistent connection

### UI/UX
- [ ] Design notification list interface
- [ ] Create settings screen for server configuration
- [ ] Add notification details view
- [ ] Implement notification history

## Phase 4: Containerization & Deployment

### Docker Setup
- [ ] Create Dockerfile for FastAPI backend
- [ ] Set up docker-compose with Redis
- [ ] Add nginx reverse proxy configuration
- [ ] Create volume mounts for persistent data

### Production Readiness
- [ ] Add proper logging throughout the system
- [ ] Implement health checks and monitoring
- [ ] Add environment-based configuration
- [ ] Create deployment documentation

## Phase 5: Future Enhancements

### Authentication & Security
- [ ] Design JWT-based authentication system
- [ ] Implement API key management
- [ ] Add HTTPS enforcement and certificate setup
- [ ] Create rate limiting and abuse prevention

### Advanced Features
- [ ] Add notification categories and filtering
- [ ] Implement notification scheduling
- [ ] Create web dashboard for notification management
- [ ] Add notification analytics and metrics

### Scalability
- [ ] Redis clustering setup
- [ ] Load balancing configuration
- [ ] Database optimization and sharding
- [ ] Performance monitoring and alerting

## Current Focus
**Phase 1: Core Backend Development** - Setting up the foundational backend infrastructure