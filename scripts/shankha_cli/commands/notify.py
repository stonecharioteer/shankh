"""
Notify command for sending notifications.
"""

import asyncio
from typing import Any, Dict, Optional

import typer
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from ..client import create_client
from ..models import NotificationPriority, NotificationRequest

console = Console()


def notify_command(
    device_id: str = typer.Argument(..., help="Target device ID"),
    title: str = typer.Option(..., "--title", "-t", help="Notification title"),
    message: str = typer.Option(..., "--message", "-m", help="Notification message"),
    priority: NotificationPriority = typer.Option(
        NotificationPriority.NORMAL, "--priority", "-p", help="Notification priority (low, normal, high, urgent)"
    ),
    category: Optional[str] = typer.Option(None, "--category", "-c", help="Notification category (optional grouping)"),
    action_url: Optional[str] = typer.Option(None, "--url", "-u", help="Action URL for clickable notifications"),
    ttl_hours: Optional[int] = typer.Option(None, "--ttl", help="Time-to-live in hours (auto-expire)"),
    metadata: Optional[str] = typer.Option(
        None, "--metadata", help="JSON metadata for custom data"
    ),
    server: Optional[str] = typer.Option(
        None, "--server", "-s", help="Server URL (auto-discovers via mDNS if not provided)"
    ),
    verbose: bool = typer.Option(False, "--verbose", "-v", help="Show detailed notification info"),
) -> None:
    """Send a notification to a device.
    
    🐚 SHANKHA NOTIFY CHEATSHEET:
    
    ✨ QUICK EXAMPLES:
    
    Basic notification:
    $ shankha notify my-phone -t "Hello" -m "Test message"
    
    High priority alert:
    $ shankha notify laptop -t "Server Alert" -m "High CPU usage" -p high
    
    Categorized with TTL:
    $ shankha notify mobile -t "Reminder" -m "Meeting in 1 hour" -c reminders --ttl 2
    
    With action URL:
    $ shankha notify tablet -t "New Email" -m "Click to read" -u https://mail.example.com
    
    Custom server:
    $ shankha notify device1 -t "Test" -m "Hello" -s http://192.168.1.100:7845
    
    📋 PRIORITY LEVELS:
    • low     - Minor notifications, subtle display
    • normal  - Standard notifications (default)  
    • high    - Important, prominent display
    • urgent  - Critical alerts, immediate attention
    
    🏷️ USEFUL CATEGORIES: system, alerts, reminders, social, work
    
    💡 TIP: Use 'shankha discover' to find available servers on your network!
    """
    
    async def send_notification():
        # Parse metadata if provided
        metadata_dict: Optional[Dict[str, Any]] = None
        if metadata:
            import json
            try:
                metadata_dict = json.loads(metadata)
            except json.JSONDecodeError as e:
                console.print(f"[red]Invalid JSON metadata: {e}[/red]")
                raise typer.Exit(1)

        # Create notification request
        notification = NotificationRequest(
            device_id=device_id,
            title=title,
            message=message,
            priority=priority,
            category=category,
            action_url=action_url,
            ttl_hours=ttl_hours,
            metadata=metadata_dict,
        )

        try:
            async with create_client(server) as client:
                if verbose:
                    console.print(f"[yellow]Sending notification to device: {device_id}[/yellow]")
                    
                response = await client.send_notification(notification)
                
                # Success output
                console.print(f"[green]✓ Notification sent successfully![/green]")
                
                if verbose:
                    # Create detailed info table
                    table = Table(title="Notification Details")
                    table.add_column("Field", style="cyan")
                    table.add_column("Value", style="white")
                    
                    table.add_row("ID", response.id)
                    table.add_row("Device ID", response.device_id)
                    table.add_row("Title", response.title)
                    table.add_row("Message", response.message[:50] + "..." if len(response.message) > 50 else response.message)
                    table.add_row("Priority", response.priority.value.upper())
                    table.add_row("Created", response.created_at.strftime("%Y-%m-%d %H:%M:%S"))
                    
                    if response.category:
                        table.add_row("Category", response.category)
                    if response.action_url:
                        table.add_row("Action URL", response.action_url)
                    if response.expires_at:
                        table.add_row("Expires", response.expires_at.strftime("%Y-%m-%d %H:%M:%S"))
                    
                    console.print(table)
                else:
                    # Simple output
                    panel = Panel(
                        f"[bold]{response.title}[/bold]\n{response.message}",
                        title=f"Sent to {device_id}",
                        border_style="green"
                    )
                    console.print(panel)

        except Exception as e:
            console.print(f"[red]Failed to send notification: {e}[/red]")
            if verbose:
                console.print_exception()
            raise typer.Exit(1)

    # Run the async function
    asyncio.run(send_notification())


def register_notify_commands(app: typer.Typer) -> None:
    """Register notify-related commands."""
    app.command("notify")(notify_command)