# Shankha Backend

FastAPI-based notification service backend with Kafka message queuing.

## Features

- REST API for notification ingestion
- Real-time WebSocket notifications  
- Kafka message queuing (KRaft mode)
- SQLite database with SQLAlchemy ORM
- mDNS service discovery
- Docker containerization

## Development

```bash
# Install dependencies
uv sync

# Run development server
uv run uvicorn main:app --reload --host 0.0.0.0 --port 7845
```

## Docker

```bash
# Build and run
docker build -t shankha-backend .
docker run -p 7845:7845 shankha-backend
```