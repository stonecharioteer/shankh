# Shankha Android App

Android client application for receiving notifications from the Shankha server.

## Architecture

Modern Android app following MVVM architecture with:
- **Kotlin** as primary language
- **Retrofit** for HTTP API communication
- **WebSocket** for real-time notification delivery
- **Room** for local notification storage
- **WorkManager** for background processing
- **Jetpack Compose** for UI (modern Android UI toolkit)

## Project Structure

```
app/
├── app/
│   ├── build.gradle.kts          # App-level build configuration
│   └── src/main/
│       ├── java/com/shankha/
│       │   ├── MainActivity.kt         # Main entry point
│       │   ├── ShankhaApplication.kt   # Application class
│       │   ├── ui/                     # UI layer (Compose screens)
│       │   │   ├── theme/              # App theming
│       │   │   ├── screens/            # Screen composables
│       │   │   │   ├── NotificationListScreen.kt
│       │   │   │   ├── SettingsScreen.kt
│       │   │   │   └── NotificationDetailScreen.kt
│       │   │   └── components/         # Reusable UI components
│       │   ├── data/                   # Data layer
│       │   │   ├── local/              # Local database (Room)
│       │   │   │   ├── dao/            # Data access objects
│       │   │   │   ├── entities/       # Room entities
│       │   │   │   └── database/       # Database setup
│       │   │   ├── remote/             # Network layer
│       │   │   │   ├── api/            # Retrofit API interfaces
│       │   │   │   ├── dto/            # Data transfer objects
│       │   │   │   └── websocket/      # WebSocket client
│       │   │   └── repository/         # Repository pattern implementation
│       │   ├── domain/                 # Business logic layer
│       │   │   ├── model/              # Domain models
│       │   │   ├── repository/         # Repository interfaces
│       │   │   └── usecase/            # Use cases
│       │   ├── presentation/           # ViewModels
│       │   │   └── viewmodel/          # Screen ViewModels
│       │   ├── service/                # Background services
│       │   │   ├── NotificationService.kt    # Foreground service
│       │   │   └── WebSocketWorker.kt        # WorkManager worker
│       │   └── util/                   # Utility classes
│       │       ├── Constants.kt        # App constants
│       │       ├── NetworkUtils.kt     # Network helpers
│       │       └── NotificationUtils.kt # Notification helpers
│       ├── res/                        # Android resources
│       │   ├── layout/                 # XML layouts (if any)
│       │   ├── values/                 # Strings, colors, dimensions
│       │   ├── drawable/               # Images and drawables
│       │   └── mipmap/                 # App icons
│       └── AndroidManifest.xml         # App manifest
├── build.gradle.kts              # Project-level build configuration
├── gradle.properties             # Gradle properties
└── settings.gradle.kts           # Gradle settings
```

## Key Features

### 1. Server Configuration
- UI to input server URL/IP address
- Automatic device registration with server
- Connection status monitoring

### 2. Notification Management
- Real-time notification reception via WebSocket
- Local storage of notifications using Room
- Notification history and details view
- System notification integration

### 3. Background Processing
- Persistent WebSocket connection management
- Automatic reconnection on network changes
- Battery optimization compliance
- WorkManager for reliable background tasks

### 4. Data Flow

```
Server → WebSocket → NotificationService → Room Database → UI
                  ↓
            Android System Notifications
```

## Technical Implementation

### Data Models
```kotlin
// Domain Models
data class Notification(
    val id: String,
    val title: String,
    val message: String,
    val priority: NotificationPriority,
    val timestamp: Long,
    val isRead: Boolean
)

data class ServerConfig(
    val baseUrl: String,
    val deviceId: String,
    val deviceName: String
)
```

### API Integration
- REST API for initial setup and fallback
- WebSocket for real-time notifications
- Automatic retry and reconnection logic
- Network state monitoring

### Background Service
- Foreground service for persistent connection
- WorkManager for periodic health checks
- Battery optimization whitelist guidance
- Graceful service lifecycle management

## Build Requirements
- Android SDK 24+ (Android 7.0)
- Kotlin 1.9+
- Gradle 8.0+
- Target SDK 34 (Android 14)

## Development Setup
```bash
# Open in Android Studio
# Sync project with Gradle files
# Connect device or start emulator
# Run app
```