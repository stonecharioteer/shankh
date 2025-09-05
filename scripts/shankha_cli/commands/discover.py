"""
Discover command for finding Shankha services.
"""

import asyncio
from typing import Optional

import typer
from rich.console import Console
from rich.table import Table

from ..discovery import discovery

console = Console()


def discover_command(
    timeout: float = typer.Option(5.0, "--timeout", "-t", help="Discovery timeout in seconds"),
    verbose: bool = typer.Option(False, "--verbose", "-v", help="Show detailed service information"),
) -> None:
    """Discover Shankha services on the network.
    
    🐚 SHANKHA DISCOVER CHEATSHEET:
    
    ✨ QUICK EXAMPLES:
    
    Find all Shankha servers:
    $ shankha discover
    
    Quick scan (2 second timeout):
    $ shankha discover -t 2
    
    Detailed service info:
    $ shankha discover --verbose
    
    🔍 WHAT IT FINDS:
    • Shankha servers running on your local network
    • Their IP addresses and ports
    • Service versions and features
    • Ready-to-use URLs for HTTP API and WebSocket
    
    📡 HOW IT WORKS:
    Uses mDNS (multicast DNS) to automatically find services advertising 
    as '_shankha._tcp.local.' on your network - zero configuration needed!
    
    💡 TIPS:
    • Run this first to see what Shankha servers are available
    • Copy the URLs from output for manual --server commands
    • Use --verbose to see original discovered IPs vs resolved client IPs
    • Increase --timeout if you have a slow network
    
    🚀 NEXT STEPS: Use discovered URLs with notify/subscribe commands!
    """
    
    async def run_discovery():
        console.print(f"[yellow]Scanning for Shankha services (timeout: {timeout}s)...[/yellow]")
        
        try:
            services = await discovery.discover(timeout)
            
            if not services:
                console.print("[red]No Shankha services found on the network[/red]")
                console.print("Make sure:")
                console.print("  • Shankha server is running")
                console.print("  • Service discovery is enabled")
                console.print("  • You're on the same network")
                console.print("  • No firewall is blocking mDNS")
                raise typer.Exit(1)

            # Create services table
            table = Table(title=f"Found {len(services)} Shankha Service(s)")
            table.add_column("Name", style="cyan")
            table.add_column("Address", style="white")
            table.add_column("Port", style="yellow")
            table.add_column("Version", style="green")
            
            if verbose:
                table.add_column("Discovered IP", style="dim")
                table.add_column("Server", style="dim")
                table.add_column("Features", style="blue")

            for service in services:
                version = service.version or "Unknown"
                
                row = [
                    service.name,
                    service.primary_address,
                    str(service.port),
                    version,
                ]
                
                if verbose:
                    features = service.properties.get("features", "")
                    row.extend([
                        service.discovered_address,
                        service.server_name,
                        features
                    ])
                
                table.add_row(*row)

            console.print(table)
            
            # Show connection examples
            if services:
                primary = services[0]
                http_url = discovery.get_service_url(primary)
                ws_url = discovery.get_websocket_url(primary)
                
                console.print(f"\nExample usage:")
                console.print(f"  HTTP API: {http_url}")
                console.print(f"  WebSocket: {ws_url}")
                console.print(f"  CLI notify: shankha notify --server {http_url} --device-id my-phone --title 'Test' --message 'Hello'")
                console.print(f"  CLI subscribe: shankha subscribe --server {ws_url} my-phone")

        except Exception as e:
            console.print("[red]Discovery failed:[/red]")
            console.print(str(e), markup=False)
            if verbose:
                console.print_exception()
            raise typer.Exit(1)

    # Run the async discovery
    asyncio.run(run_discovery())


def register_discover_commands(app: typer.Typer) -> None:
    """Register discover-related commands."""
    app.command("discover")(discover_command)