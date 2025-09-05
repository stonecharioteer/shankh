"""
Subscribe command for receiving notifications via WebSocket.
"""

import asyncio
import json
import signal
from datetime import datetime
from typing import Optional

import typer
import websockets
from rich.console import Console
from rich.live import Live
from rich.panel import Panel
from rich.table import Table
from websockets.exceptions import ConnectionClosed, WebSocketException

from ..discovery import discovery
from ..models import WebSocketMessage

console = Console()


class NotificationSubscriber:
    """WebSocket subscriber for notifications."""

    def __init__(self, device_id: str, websocket_url: str) -> None:
        self.device_id = device_id
        self.websocket_url = websocket_url
        self.notifications_received = 0
        self.connected = False
        self.should_stop = False

    async def connect_and_subscribe(self) -> None:
        """Connect to WebSocket and subscribe to notifications."""
        max_retries = 3
        retry_delay = 2.0

        for attempt in range(max_retries):
            try:
                console.print(f"[yellow]Connecting to {self.websocket_url}[/yellow]")
                
                async with websockets.connect(
                    f"{self.websocket_url}/ws/{self.device_id}",
                    ping_interval=30,
                    ping_timeout=10,
                    close_timeout=1,  # Quick close on exit
                ) as websocket:
                    self.connected = True
                    console.print(f"[green]✓ Connected! Listening for notifications...[/green]")
                    console.print("[dim]Press Ctrl+C to stop[/dim]\n")

                    try:
                        await self.listen_for_notifications(websocket)
                    except (KeyboardInterrupt, asyncio.CancelledError):
                        console.print("\n[yellow]Closing connection...[/yellow]")
                        self.should_stop = True
                        break
                    break

            except ConnectionClosed:
                console.print("[yellow]Connection closed by server[/yellow]")
                break
            except WebSocketException as e:
                console.print(f"[red]WebSocket error: {e}[/red]")
                if attempt < max_retries - 1:
                    console.print(f"[yellow]Retrying in {retry_delay}s... (attempt {attempt + 2}/{max_retries})[/yellow]")
                    await asyncio.sleep(retry_delay)
                    retry_delay *= 2
                else:
                    console.print("[red]Failed to connect after all retries[/red]")
                    raise
            except Exception as e:
                console.print(f"[red]Connection error: {e}[/red]")
                break
        
        self.connected = False

    async def listen_for_notifications(self, websocket) -> None:
        """Listen for incoming notifications."""
        try:
            while not self.should_stop:
                try:
                    # Use wait_for with timeout to make it responsive to should_stop
                    message = await asyncio.wait_for(websocket.recv(), timeout=1.0)
                    
                    try:
                        data = json.loads(message)
                        ws_message = WebSocketMessage(**data)
                        
                        if ws_message.type == "notification":
                            await self.handle_notification(ws_message, websocket)
                        elif ws_message.type == "heartbeat":
                            await self.handle_heartbeat(ws_message)
                        elif ws_message.type == "error":
                            await self.handle_error(ws_message)
                        
                    except json.JSONDecodeError:
                        console.print(f"[red]Received invalid JSON: {message}[/red]")
                    except Exception as e:
                        console.print(f"[red]Error processing message: {e}[/red]")
                        
                except asyncio.TimeoutError:
                    # Timeout is normal, just continue the loop to check should_stop
                    continue
                except ConnectionClosed:
                    console.print("[yellow]Connection closed by server[/yellow]")
                    break
                    
        except Exception as e:
            console.print(f"[red]Error listening for messages: {e}[/red]")

    async def handle_notification(self, message: WebSocketMessage, websocket) -> None:
        """Handle incoming notification."""
        self.notifications_received += 1
        data = message.data or {}
        
        # Create notification display
        notification_time = datetime.now().strftime("%H:%M:%S")
        priority = data.get("priority", "normal").upper()
        
        # Color based on priority
        priority_colors = {
            "LOW": "dim white",
            "NORMAL": "white", 
            "HIGH": "yellow",
            "URGENT": "red bold"
        }
        priority_color = priority_colors.get(priority, "white")
        
        # Create notification panel
        content = f"[{priority_color}]{data.get('title', 'No Title')}[/{priority_color}]\n"
        content += f"{data.get('message', 'No message')}\n\n"
        content += f"[dim]Priority: {priority} | Time: {notification_time}"
        
        if data.get("category"):
            content += f" | Category: {data['category']}"
        
        content += f"[/dim]"
        
        panel = Panel(
            content,
            title=f"🐚 Notification #{self.notifications_received}",
            border_style=priority_colors.get(priority, "white").split()[0],
            width=80
        )
        
        console.print(panel)
        
        # Send acknowledgment
        if message.data and message.data.get("notification_id"):
            ack_message = {
                "type": "ack",
                "notification_id": message.data["notification_id"],
                "acknowledged_at": datetime.now().isoformat()
            }
            await websocket.send(json.dumps(ack_message))

    async def handle_heartbeat(self, message: WebSocketMessage) -> None:
        """Handle heartbeat message."""
        # Just acknowledge we're still alive - no display needed
        pass

    async def handle_error(self, message: WebSocketMessage) -> None:
        """Handle error message."""
        error_code = message.data.get("error_code", "UNKNOWN") if message.data else "UNKNOWN"
        error_message = message.data.get("error_message", "Unknown error") if message.data else "Unknown error"
        
        console.print(f"[red]Server Error [{error_code}]: {error_message}[/red]")

    def stop(self) -> None:
        """Signal to stop the subscriber."""
        self.should_stop = True


def subscribe_command(
    device_id: str = typer.Argument(..., help="Device ID to subscribe for"),
    server: Optional[str] = typer.Option(
        None, "--server", "-s", help="WebSocket URL (auto-discovers via mDNS if not provided)"
    ),
    auto_ack: bool = typer.Option(
        True, "--auto-ack/--no-auto-ack", help="Automatically acknowledge received notifications"
    ),
    verbose: bool = typer.Option(False, "--verbose", "-v", help="Show detailed connection and notification info"),
) -> None:
    """Subscribe to real-time notifications for a device.
    
    🐚 SHANKHA SUBSCRIBE CHEATSHEET:
    
    ✨ QUICK EXAMPLES:
    
    Subscribe to your device:
    $ shankha subscribe my-phone
    
    Subscribe with verbose details:
    $ shankha subscribe laptop --verbose
    
    Subscribe without auto-acknowledgment:
    $ shankha subscribe tablet --no-auto-ack
    
    Subscribe to specific server:
    $ shankha subscribe device1 -s ws://192.168.1.100:7845
    
    🔄 WHAT HAPPENS:
    1. 📡 Auto-discovers Shankha server via mDNS (unless -s specified)
    2. 🔗 Establishes WebSocket connection to server
    3. 👂 Listens for real-time notifications for your device ID
    4. 🎨 Displays notifications with beautiful formatting and priority colors
    5. ✅ Auto-acknowledges notifications (unless --no-auto-ack)
    
    🎨 NOTIFICATION DISPLAY:
    • LOW priority    - Dim white text
    • NORMAL priority - White text (default)
    • HIGH priority   - Yellow text  
    • URGENT priority - Red bold text
    
    💡 TIPS:
    • Press Ctrl+C to stop subscribing
    • Use different terminals to subscribe to multiple devices
    • Send test notifications with: shankha notify <device-id> -t "Test" -m "Hello"
    • Use 'shankha discover' to find available servers first
    
    🚀 WORKFLOW: Start subscribing, then send notifications from another terminal!
    """
    
    async def run_subscriber():
        websocket_url = server
        
        # Auto-discover if no server specified
        if not websocket_url:
            console.print("[yellow]Discovering Shankha services...[/yellow]")
            service = await discovery.find_primary_service()
            if not service:
                console.print("[red]No Shankha service found on network[/red]")
                raise typer.Exit(1)
            
            websocket_url = discovery.get_websocket_url(service)
            console.print(f"[green]Found service at {websocket_url}[/green]")

        # Create subscriber
        subscriber = NotificationSubscriber(device_id, websocket_url)
        
        try:
            # Show connection info
            if verbose:
                table = Table(title="Subscription Details")
                table.add_column("Setting", style="cyan")
                table.add_column("Value", style="white")
                
                table.add_row("Device ID", device_id)
                table.add_row("WebSocket URL", websocket_url)
                table.add_row("Auto-acknowledge", "Yes" if auto_ack else "No")
                
                console.print(table)

            await subscriber.connect_and_subscribe()
            
        except KeyboardInterrupt:
            console.print("\n[yellow]Interrupted by user[/yellow]")
        except Exception as e:
            console.print(f"[red]Subscription failed: {e}[/red]")
            if verbose:
                console.print_exception()
            raise typer.Exit(1)
        finally:
            console.print(f"\n[green]Received {subscriber.notifications_received} notifications total[/green]")

    # Run the async subscriber with proper signal handling
    try:
        if hasattr(signal, 'SIGINT'):
            # Setup signal handler
            def signal_handler(signum, frame):
                console.print("\n[yellow]Interrupted by signal, stopping...[/yellow]")
                raise KeyboardInterrupt()
            
            signal.signal(signal.SIGINT, signal_handler)
            
        asyncio.run(run_subscriber())
    except KeyboardInterrupt:
        console.print("[yellow]Subscription stopped by user[/yellow]")
        raise typer.Exit(0)


def register_subscribe_commands(app: typer.Typer) -> None:
    """Register subscribe-related commands."""
    app.command("subscribe")(subscribe_command)