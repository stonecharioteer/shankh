# Shankha Development Justfile

# Show available commands
default:
    @just --list

# Start services
up:
    cd backend && uv export --format requirements-txt --no-editable | sed '/^\.$/d' > requirements.txt
    docker compose up -d --build

# Restart services (rebuild and start)
restart: down up

# Stop services
down:
    docker compose down

# View logs
logs:
    docker compose logs -f

# Check service health
health:
    curl -f http://localhost:7845/health || echo "Backend not accessible"

# Install CLI dependencies
cli-install:
    cd scripts && uv sync

# Discover services on network
discover:
    cd scripts && uv run shankha discover

# Send test notification
notify device_id="test-device":
    cd scripts && uv run shankha notify {{device_id}} --title "Test" --message "Hello from Shankha!"

# Subscribe to notifications
subscribe device_id="test-device":
    cd scripts && uv run shankha subscribe {{device_id}}