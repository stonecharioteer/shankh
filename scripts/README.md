# Shankha CLI Tools

Command-line interface for testing and interacting with Shankha notification service.

## Installation

```bash
cd scripts/
uv sync
```

## Usage

### Discover Services
```bash
uv run shankha discover
```

### Send Notification
```bash
# Send to specific server
uv run shankha notify --server http://192.168.1.100:7845 --device-id my-phone --title "Test" --message "Hello World"

# Auto-discover server and send
uv run shankha notify --device-id my-phone --title "Test" --message "Hello World"

# Send with priority and category
uv run shankha notify --device-id my-phone --title "Alert" --message "System update" --priority high --category system
```

### Subscribe to Notifications
```bash
# Auto-discover and subscribe
uv run shankha subscribe --device-id my-phone

# Subscribe to specific server
uv run shankha subscribe --server ws://192.168.1.100:7845 --device-id my-phone
```

## Commands

- `discover` - Find Shankha services on the network
- `notify` - Send a notification to a device
- `subscribe` - Listen for real-time notifications via WebSocket
- `register` - Register a new device with the server
- `list` - List notifications for a device
- `status` - Check server status