"""
Main CLI application for Shankha.
"""

import typer
from rich.console import Console
from rich.panel import Panel

from . import __version__
from .commands.discover import register_discover_commands
from .commands.notify import register_notify_commands
from .commands.subscribe import register_subscribe_commands

console = Console()

app = typer.Typer(
    name="shankha",
    help="🐚 Shankha - Self-hosted notification service CLI",
    no_args_is_help=True,
    rich_markup_mode="rich",
)


@app.callback()
def main(
    version: bool = typer.Option(
        None, "--version", "-V", help="Show version and exit", is_flag=True
    ),
) -> None:
    """
    🐚 Shankha CLI - Self-hosted notification service toolkit.
    
    ✨ QUICK START WORKFLOW:
    
    1. [bold cyan]shankha discover[/bold cyan]        - Find Shankha servers on your network
    2. [bold green]shankha subscribe my-phone[/bold green]  - Listen for notifications (in one terminal)  
    3. [bold yellow]shankha notify my-phone -t "Hello" -m "Test"[/bold yellow] - Send notification (in another terminal)
    
    🎯 MAIN COMMANDS:
    
    • [bold]discover[/bold]   - Auto-find Shankha servers via mDNS (zero-config!)
    • [bold]notify[/bold]     - Send notifications with priorities and rich formatting
    • [bold]subscribe[/bold]  - Real-time WebSocket listener with beautiful display
    • [bold]status[/bold]     - Check server health and connectivity
    • [bold]register[/bold]   - Register devices with the server
    • [bold]list[/bold]       - View notification history for devices
    
    💡 TIP: All commands auto-discover servers, or use --server for specific URLs.
    Use [bold]--help[/bold] on any command for detailed examples and cheatsheets!
    """
    if version:
        console.print(f"[bold cyan]Shankha CLI[/bold cyan] version [green]{__version__}[/green]")
        raise typer.Exit()


@app.command("version")
def version_command() -> None:
    """Show version information."""
    panel = Panel(
        f"[bold cyan]Shankha CLI[/bold cyan]\n"
        f"Version: [green]{__version__}[/green]\n"
        f"Description: CLI tools for Shankha notification service",
        title="🐚 Version Info",
        border_style="cyan",
    )
    console.print(panel)


# Additional utility commands
@app.command("status")
def status_command(
    server: str = typer.Option(None, "--server", "-s", help="Server URL to check")
) -> None:
    """Check server status and health."""
    import asyncio
    from .client import create_client
    
    async def check_status():
        try:
            async with create_client(server) as client:
                health = await client.health_check()
                
                panel = Panel(
                    f"[green]✓ Server is healthy[/green]\n"
                    f"Status: {health.get('status', 'Unknown')}\n"
                    f"Version: {health.get('version', 'Unknown')}\n"
                    f"Timestamp: {health.get('timestamp', 'Unknown')}",
                    title="🏥 Server Health",
                    border_style="green",
                )
                console.print(panel)
                
        except Exception as e:
            console.print(f"[red]❌ Server health check failed: {e}[/red]")
            raise typer.Exit(1)
    
    asyncio.run(check_status())


@app.command("register")
def register_command(
    device_id: str = typer.Argument(..., help="Device ID to register"),
    name: str = typer.Option("CLI Device", "--name", "-n", help="Device name"),
    server: str = typer.Option(None, "--server", "-s", help="Server URL"),
) -> None:
    """Register a new device with the server."""
    import asyncio
    from .client import create_client
    from .models import DeviceRegistration
    
    async def register_device():
        device = DeviceRegistration(
            name=name,
            registration_token=f"cli-{device_id}",
        )
        
        try:
            async with create_client(server) as client:
                result = await client.register_device(device)
                
                if result.get("success"):
                    console.print(f"[green]✓ Device '{name}' registered successfully![/green]")
                    console.print(f"Device ID: [cyan]{device_id}[/cyan]")
                else:
                    console.print(f"[red]❌ Registration failed: {result.get('message')}[/red]")
                    raise typer.Exit(1)
                    
        except Exception as e:
            console.print(f"[red]❌ Registration failed: {e}[/red]")
            raise typer.Exit(1)
    
    asyncio.run(register_device())


@app.command("list")
def list_command(
    device_id: str = typer.Argument(..., help="Device ID"),
    limit: int = typer.Option(10, "--limit", "-l", help="Number of notifications to show"),
    server: str = typer.Option(None, "--server", "-s", help="Server URL"),
) -> None:
    """List notifications for a device."""
    import asyncio
    from rich.table import Table
    from .client import create_client
    
    async def list_notifications():
        try:
            async with create_client(server) as client:
                notifications = await client.get_notifications(device_id, limit=limit)
                
                if not notifications:
                    console.print(f"[yellow]No notifications found for device: {device_id}[/yellow]")
                    return
                
                table = Table(title=f"Notifications for {device_id}")
                table.add_column("ID", style="dim", width=8)
                table.add_column("Title", style="cyan")
                table.add_column("Priority", style="yellow")
                table.add_column("Created", style="green")
                table.add_column("Status", style="white")
                
                for notif in notifications:
                    status = "✓" if notif.is_delivered else "⏳"
                    if notif.is_acknowledged:
                        status += " ✓"
                    
                    table.add_row(
                        notif.id[:8],
                        notif.title[:30],
                        notif.priority.value.upper(),
                        notif.created_at.strftime("%m/%d %H:%M"),
                        status,
                    )
                
                console.print(table)
                
        except Exception as e:
            console.print(f"[red]❌ Failed to list notifications: {e}[/red]")
            raise typer.Exit(1)
    
    asyncio.run(list_notifications())


# Register command modules
register_discover_commands(app)
register_notify_commands(app)
register_subscribe_commands(app)

if __name__ == "__main__":
    app()