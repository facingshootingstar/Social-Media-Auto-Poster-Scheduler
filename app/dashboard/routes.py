"""
Dashboard routes and API endpoints.
"""

import os
from flask import Blueprint, render_template, jsonify, request, current_app
from app.models.post import PostHistory
from app.sources.csv_reader import CSVSourceReader

dashboard_bp = Blueprint("dashboard", __name__)


@dashboard_bp.route("/")
def index():
    """Main dashboard page."""
    settings = current_app.config["SETTINGS"]
    history = PostHistory(settings.history_file)

    stats = history.get_stats()
    platform_status = settings.get_platform_status()
    recent_posts = history.get_all(limit=10)

    return render_template(
        "index.html",
        stats=stats,
        platform_status=platform_status,
        recent_posts=recent_posts,
    )


@dashboard_bp.route("/history")
def history_page():
    """Post history page."""
    settings = current_app.config["SETTINGS"]
    history = PostHistory(settings.history_file)

    page = request.args.get("page", 1, type=int)
    per_page = 25
    all_records = history.get_all(limit=per_page * page)

    start = (page - 1) * per_page
    records = all_records[start:start + per_page]

    return render_template(
        "history.html",
        records=records,
        page=page,
        total=len(all_records),
    )


@dashboard_bp.route("/schedule")
def schedule_page():
    """View scheduled posts."""
    settings = current_app.config["SETTINGS"]

    posts = []
    data_dir = settings.data_dir

    for fname in os.listdir(data_dir):
        if fname.endswith(".csv"):
            try:
                reader = CSVSourceReader(os.path.join(data_dir, fname))
                posts.extend(reader.read_all())
            except Exception:
                continue

    scheduled = [p for p in posts if p.status in ("pending", "scheduled")]
    completed = [p for p in posts if p.status == "posted"]

    return render_template(
        "schedule.html",
        scheduled=scheduled,
        completed=completed,
    )


# ─── REST API Endpoints ─────────────────────────────────────────────

@dashboard_bp.route("/api/stats")
def api_stats():
    """Get statistics as JSON."""
    settings = current_app.config["SETTINGS"]
    history = PostHistory(settings.history_file)
    return jsonify(history.get_stats())


@dashboard_bp.route("/api/history")
def api_history():
    """Get post history as JSON."""
    settings = current_app.config["SETTINGS"]
    history = PostHistory(settings.history_file)
    limit = request.args.get("limit", 50, type=int)
    return jsonify(history.get_all(limit=limit))


@dashboard_bp.route("/api/platforms")
def api_platforms():
    """Get platform configuration status."""
    settings = current_app.config["SETTINGS"]
    return jsonify(settings.get_platform_status())


@dashboard_bp.route("/api/health")
def api_health():
    """Health check endpoint."""
    return jsonify({"status": "healthy", "service": "Social Media Auto Poster"})
