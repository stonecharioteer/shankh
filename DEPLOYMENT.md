# 🐚 Shankha Deployment Guide

Complete guide for deploying Shankha notification service using Docker.

## 🐳 Docker Setup

### Prerequisites
- Docker Engine 20.10+
- Docker Compose 2.0+
- At least 2GB RAM available
- Ports 7845, 9092, 8080 available

### Quick Start

1. **Clone and navigate to project**
   ```bash
   git clone <repo-url>
   cd shankha
   ```

2. **Create environment file**
   ```bash
   cp .env.example .env
   # Edit .env with your settings
   ```

3. **Start services**
   ```bash
   # Production deployment
   docker-compose up -d
   
   # Development with monitoring
   docker-compose -f docker-compose.yml -f docker-compose.dev.yml up -d
   ```

4. **Verify deployment**
   ```bash
   # Check service health
   curl http://localhost:7845/health
   
   # View logs
   docker-compose logs -f shankha-backend
   ```

## 🏗️ Architecture Overview

### Services

#### **Shankha Backend** (`shankha-backend`)
- **Port**: 7845
- **Technology**: FastAPI + Python 3.12
- **Features**: REST API, WebSocket, mDNS discovery
- **Storage**: SQLite database, Kafka queue

#### **Apache Kafka** (`kafka`) 
- **Port**: 9092 (internal), 9093 (controller)
- **Mode**: KRaft (no Zookeeper required)
- **Topics**: Auto-created `shankha-notifications`
- **Configuration**: Single broker, 3 partitions

#### **Kafka UI** (`kafka-ui`) - *Optional*
- **Port**: 8080
- **Purpose**: Monitor Kafka topics and messages
- **Profile**: `monitoring` (development always enabled)

### Multi-Stage Docker Build

The backend Dockerfile uses multi-stage builds for optimal performance:

```dockerfile
# Stage 1: Builder - Install dependencies with uv
FROM python:3.12-slim as builder
RUN pip install uv
COPY pyproject.toml .python-version ./
RUN uv venv /opt/venv && uv sync --frozen

# Stage 2: Production - Copy venv and app code
FROM python:3.12-slim as production
COPY --from=builder /opt/venv /opt/venv
COPY . .
```

**Benefits**:
- ⚡ Fast builds with dependency caching
- 🗜️ Smaller final image (no build tools)
- 🔒 Security (non-root user)
- 📦 Optimized layer caching

## 🚀 Deployment Options

### Production Deployment
```bash
# Start core services
docker-compose up -d

# View services
docker-compose ps

# Scale backend (if needed)
docker-compose up -d --scale shankha-backend=2
```

### Development Deployment
```bash
# Start with development settings and Kafka UI
docker-compose -f docker-compose.yml -f docker-compose.dev.yml up -d

# Include Redis for testing
docker-compose -f docker-compose.yml -f docker-compose.dev.yml --profile redis up -d

# Include PostgreSQL instead of SQLite
docker-compose -f docker-compose.yml -f docker-compose.dev.yml --profile postgres up -d
```

### Monitoring Setup
```bash
# Enable Kafka UI for monitoring
docker-compose --profile monitoring up -d

# Access Kafka UI
open http://localhost:8080
```

## ⚙️ Configuration

### Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `HOST` | `0.0.0.0` | Server bind address |
| `PORT` | `7845` | Server port |
| `DEBUG` | `false` | Enable debug logging |
| `DATABASE_URL` | `sqlite:///./data/shankha.db` | Database connection |
| `KAFKA_BOOTSTRAP_SERVERS` | `kafka:9092` | Kafka servers |
| `KAFKA_TOPIC` | `shankha-notifications` | Kafka topic name |
| `SERVICE_DISCOVERY_ENABLED` | `true` | Enable mDNS discovery |

### Volume Mounts

| Volume | Purpose | Path |
|--------|---------|------|
| `backend_data` | SQLite database | `/app/data` |
| `backend_logs` | Application logs | `/app/logs` |
| `kafka_data` | Kafka storage | `/var/lib/kafka/data` |

### Network Configuration

- **Network**: `shankha-network` (bridge)
- **Service Discovery**: mDNS on `_shankha._tcp.local.`
- **Internal Communication**: Services communicate via service names

## 🔧 Management Commands

### Service Management
```bash
# View service status
docker-compose ps

# View logs
docker-compose logs -f shankha-backend
docker-compose logs kafka

# Restart services
docker-compose restart shankha-backend

# Scale services
docker-compose up -d --scale shankha-backend=3
```

### Data Management
```bash
# Backup database
docker-compose exec shankha-backend cp /app/data/shankha.db /app/data/backup.db

# Access Kafka topics
docker-compose exec kafka kafka-topics.sh --bootstrap-server localhost:9092 --list

# View Kafka messages
docker-compose exec kafka kafka-console-consumer.sh --bootstrap-server localhost:9092 --topic shankha-notifications --from-beginning
```

### Health Checks
```bash
# Backend health
curl http://localhost:7845/health

# Kafka health
docker-compose exec kafka kafka-broker-api-versions.sh --bootstrap-server localhost:9092
```

## 🐛 Troubleshooting

### Common Issues

#### **Service won't start**
```bash
# Check logs
docker-compose logs shankha-backend

# Verify ports
netstat -tulpn | grep 7845

# Check dependencies
docker-compose ps kafka
```

#### **Kafka connection issues**
```bash
# Verify Kafka is healthy
docker-compose exec kafka kafka-topics.sh --bootstrap-server localhost:9092 --list

# Check network connectivity
docker-compose exec shankha-backend ping kafka
```

#### **Service discovery not working**
- Check firewall settings for mDNS (port 5353)
- Verify `SERVICE_DISCOVERY_ENABLED=true`
- Ensure same network segment

#### **Database issues**
```bash
# Check database file
docker-compose exec shankha-backend ls -la /app/data/

# Reset database
docker-compose down -v
docker-compose up -d
```

### Performance Tuning

#### **Memory Settings**
```yaml
# In docker-compose.yml, add memory limits
services:
  shankha-backend:
    deploy:
      resources:
        limits:
          memory: 512M
        reservations:
          memory: 256M
```

#### **Kafka Optimization**
```yaml
kafka:
  environment:
    # Increase for high throughput
    KAFKA_NUM_NETWORK_THREADS: 8
    KAFKA_NUM_IO_THREADS: 8
    KAFKA_SOCKET_SEND_BUFFER_BYTES: 102400
    KAFKA_SOCKET_RECEIVE_BUFFER_BYTES: 102400
```

## 🔒 Security Considerations

### Production Hardening

1. **Use secrets for sensitive data**
   ```yaml
   services:
     shankha-backend:
       secrets:
         - db_password
   secrets:
     db_password:
       file: ./secrets/db_password.txt
   ```

2. **Enable authentication** (future)
   ```bash
   # Generate secret key
   openssl rand -hex 32
   ```

3. **Network security**
   ```yaml
   # Custom network with restricted access
   networks:
     shankha-internal:
       driver: bridge
       internal: true
   ```

4. **Resource limits**
   ```yaml
   deploy:
     resources:
       limits:
         cpus: '1.0'
         memory: 1G
   ```

## 📊 Monitoring

### Metrics Collection
- Kafka UI: Topic throughput, consumer lag
- Docker stats: Resource usage
- Application logs: Error rates, response times

### Log Management
```bash
# Configure log rotation
echo '{"log-driver": "json-file", "log-opts": {"max-size": "10m", "max-file": "3"}}' | sudo tee /etc/docker/daemon.json
```

## 🚀 Production Deployment

### Recommended Production Setup
```bash
# 1. Create production environment
cp .env.example .env.prod

# 2. Configure production values
vim .env.prod

# 3. Deploy with production compose
docker-compose -f docker-compose.yml --env-file .env.prod up -d

# 4. Enable monitoring
docker-compose --profile monitoring up -d

# 5. Setup log aggregation
docker-compose logs --follow > shankha.log &
```

### Backup Strategy
```bash
# Daily backup script
#!/bin/bash
docker-compose exec shankha-backend sqlite3 /app/data/shankha.db ".backup /app/data/backup-$(date +%Y%m%d).db"
```

This deployment guide provides everything needed to run Shankha in production or development environments with proper Docker containerization!