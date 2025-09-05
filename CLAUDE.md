# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

**Shankha** (Sanskrit: शङ्ख) is a self-hosted notification service for Android phones. This is an early-stage project currently in initial development.

## Current State

This repository is in its initial phase with only basic project documentation. No source code, build system, or development infrastructure has been implemented yet.

## Development Setup

As this project is just beginning, standard development commands and build processes have not been established. When implementing the notification service:

- Consider the target platform (Android integration suggests Java/Kotlin, Python, Go, or Node.js as potential implementation languages)
- Plan for self-hosting requirements (Docker containers, systemd services, or similar deployment methods)
- Design notification handling for Android devices (likely using FCM, WebSockets, or direct HTTP endpoints)

## Architecture Considerations

Since this is a notification service for Android phones:
- Will need client-server architecture with Android app component (Kotlin-based)
- Server component for hosting and message routing (FastAPI with Python)
- Authentication and device registration system
- Message persistence and delivery confirmation mechanisms
- REST API and WebSocket connections for real-time notifications
- Redis for message queuing, SQLite for persistence

## Development Commands

### Backend Development
```bash
cd backend/
uv sync                           # Install dependencies
uv run uvicorn main:app --reload  # Run development server
uv run pytest                     # Run tests
uv run ruff check .               # Lint code
uv run mypy .                     # Type checking
```

### CLI Testing
```bash
cd scripts/
uv sync                           # Install CLI dependencies
uv run shankha discover           # Find Shankha services
uv run shankha notify device-id --title "Test" --message "Hello"  # Send notification
uv run shankha subscribe device-id  # Listen for notifications
```

### Docker Deployment
```bash
# Development
docker-compose up -d

# With monitoring
docker-compose --profile monitoring up -d

# Production
docker-compose -f docker-compose.yml --env-file .env.prod up -d
```

## Project Structure

### Backend (`backend/`)
- **FastAPI** server with typed Python using uv
- **Kafka** message queuing (KRaft mode, no Zookeeper)
- **SQLite** for persistence with SQLAlchemy ORM
- **mDNS** service discovery on port 7845
- **WebSocket** for real-time notifications
- **Multi-stage Docker** build for fast deployments

### CLI Tools (`scripts/`)  
- **Typer-based** CLI with Rich UI
- **Auto-discovery** of Shankha services
- **WebSocket client** for real-time subscription
- **HTTP client** for REST API testing

### Android App (`app/`)
- **Kotlin-based** Android application (planned)
- **Modern architecture** with MVVM and Jetpack Compose
- **Auto-discovery** via mDNS scanning
- **Real-time** WebSocket connection to server

## Deployment

See [DEPLOYMENT.md](./DEPLOYMENT.md) for complete Docker deployment guide.