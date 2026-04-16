"""
Social Media Auto Poster & Scheduler
=====================================
Main entry point for the application.
Supports CLI commands: run, schedule, dashboard, post-now, history
"""

import argparse
import sys
import signal
from rich.console import Console
from rich.panel import Panel
from rich.text import Text

from app.config import Settings
from app.scheduler import PostScheduler
from app.poster import PostManager
from app.utils.logger import setup_logger
from app.sources.csv_reader import CSVSourceReader
from app.sources.google_sheets import GoogleSheetsReader

console = Console()
logger = setup_logger(__name__)

BANNER = """
╔═══════════════════════════════════════════════════════╗
║     📱 Social Media Auto Poster & Scheduler 📱      ║
║                                                       ║
║   Automate your social media presence across          ║
║   LinkedIn • X/Twitter • Instagram                    ║
╚═══════════════════════════════════════════════════════╝
"""


def signal_handler(sig, frame):
    """Handle graceful shutdown."""
    console.print("\n[bold yellow]⚠ Shutting down gracefully...[/bold yellow]")
    sys.exit(0)


def cmd_run(args):
    """Run the scheduler daemon."""
    settings = Settings()
    scheduler = PostScheduler(settings)

    console.print(Panel(
        "[bold green]Scheduler started![/bold green]\n"
        "Monitoring for scheduled posts...\n"
        "Press Ctrl+C to stop.",
        title="🚀 Auto Poster Active",
        border_style="green"
    ))

    try:
        scheduler.start()
    except KeyboardInterrupt:
        scheduler.stop()
        console.print("[bold yellow]Scheduler stopped.[/bold yellow]")


def cmd_post_now(args):
    """Post immediately from a source."""
    settings = Settings()
    manager = PostManager(settings)

    source = args.source
    platforms = [p.strip() for p in args.platforms.split(",")]

    console.print(f"[bold cyan]📤 Posting from: {source}[/bold cyan]")
    console.print(f"[bold cyan]📡 Platforms: {', '.join(platforms)}[/bold cyan]")

    if source.endswith(".csv"):
        reader = CSVSourceReader(source)
    else:
        reader = GoogleSheetsReader(settings, source)

    posts = reader.read_pending()

    if not posts:
        console.print("[bold yellow]No pending posts found.[/bold yellow]")
        return

    console.print(f"[bold green]Found {len(posts)} pending post(s).[/bold green]")

    for post in posts:
        results = manager.publish(post, platforms)
        for platform, result in results.items():
            status = "✅" if result["success"] else "❌"
            console.print(f"  {status} {platform}: {result['message']}")

    reader.mark_posted(posts)
    console.print("[bold green]✅ All posts processed.[/bold green]")


def cmd_schedule(args):
    """Add posts to the schedule queue."""
    settings = Settings()
    source = args.source

    if source.endswith(".csv"):
        reader = CSVSourceReader(source)
    else:
        reader = GoogleSheetsReader(settings, source)

    posts = reader.read_all()
    scheduled = [p for p in posts if p.scheduled_time and p.status == "scheduled"]

    console.print(Panel(
        f"[bold]Total posts: {len(posts)}[/bold]\n"
        f"[bold green]Scheduled: {len(scheduled)}[/bold green]\n"
        f"[bold yellow]Pending: {len(posts) - len(scheduled)}[/bold yellow]",
        title="📅 Schedule Summary",
        border_style="cyan"
    ))

    from rich.table import Table
    table = Table(title="Scheduled Posts", show_lines=True)
    table.add_column("ID", style="dim", width=6)
    table.add_column("Content", style="cyan", max_width=40)
    table.add_column("Platforms", style="green")
    table.add_column("Scheduled Time", style="yellow")
    table.add_column("Status", style="magenta")

    for post in posts[:20]:
        content_preview = (post.content[:37] + "...") if len(post.content) > 40 else post.content
        table.add_row(
            str(post.id),
            content_preview,
            ", ".join(post.platforms),
            str(post.scheduled_time or "Immediate"),
            post.status
        )

    console.print(table)


def cmd_history(args):
    """Show post history."""
    from app.models.post import PostHistory
    history = PostHistory()
    records = history.get_all(limit=args.limit)

    if not records:
        console.print("[bold yellow]No post history found.[/bold yellow]")
        return

    from rich.table import Table
    table = Table(title="📜 Post History", show_lines=True)
    table.add_column("Timestamp", style="dim")
    table.add_column("Platform", style="cyan")
    table.add_column("Content", max_width=35)
    table.add_column("Status", style="green")
    table.add_column("Post ID", style="dim")

    for record in records:
        status_style = "green" if record.get("success") else "red"
        status_text = "✅ Success" if record.get("success") else "❌ Failed"
        content = record.get("content", "")
        content_preview = (content[:32] + "...") if len(content) > 35 else content
        table.add_row(
            record.get("timestamp", "N/A"),
            record.get("platform", "N/A"),
            content_preview,
            f"[{status_style}]{status_text}[/{status_style}]",
            record.get("post_id", "N/A")
        )

    console.print(table)


def cmd_dashboard(args):
    """Launch the web dashboard."""
    settings = Settings()
    from app.dashboard import create_app
    app = create_app(settings)

    console.print(Panel(
        f"[bold green]Dashboard running at http://127.0.0.1:{args.port}[/bold green]\n"
        "Press Ctrl+C to stop.",
        title="🌐 Web Dashboard",
        border_style="blue"
    ))

    app.run(host="0.0.0.0", port=args.port, debug=args.debug)


def main():
    signal.signal(signal.SIGINT, signal_handler)

    console.print(Text(BANNER, style="bold cyan"))

    parser = argparse.ArgumentParser(
        description="Social Media Auto Poster & Scheduler",
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # --- run ---
    run_parser = subparsers.add_parser("run", help="Start the scheduler daemon")
    run_parser.set_defaults(func=cmd_run)

    # --- post-now ---
    post_parser = subparsers.add_parser("post-now", help="Post immediately from source")
    post_parser.add_argument("--source", required=True, help="CSV file path or Google Sheet ID")
    post_parser.add_argument("--platforms", default="twitter,linkedin,instagram",
                             help="Comma-separated platforms (twitter,linkedin,instagram)")
    post_parser.set_defaults(func=cmd_post_now)

    # --- schedule ---
    sched_parser = subparsers.add_parser("schedule", help="View scheduled posts")
    sched_parser.add_argument("--source", required=True, help="CSV file path or Google Sheet ID")
    sched_parser.set_defaults(func=cmd_schedule)

    # --- history ---
    hist_parser = subparsers.add_parser("history", help="View post history")
    hist_parser.add_argument("--limit", type=int, default=25, help="Number of records to show")
    hist_parser.set_defaults(func=cmd_history)

    # --- dashboard ---
    dash_parser = subparsers.add_parser("dashboard", help="Launch web dashboard")
    dash_parser.add_argument("--port", type=int, default=5000, help="Port number")
    dash_parser.add_argument("--debug", action="store_true", help="Enable debug mode")
    dash_parser.set_defaults(func=cmd_dashboard)

    args = parser.parse_args()

    if args.command is None:
        parser.print_help()
        sys.exit(1)

    args.func(args)


if __name__ == "__main__":
    main()
