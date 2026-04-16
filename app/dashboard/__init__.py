"""
Flask web dashboard for monitoring and managing scheduled posts.
"""

from flask import Flask
from app.config import Settings


def create_app(settings: Settings = None) -> Flask:
    """Create and configure the Flask application."""
    app = Flask(
        __name__,
        template_folder="templates",
        static_folder="static",
    )

    app.config["SECRET_KEY"] = "autoposter-dashboard-secret-key"

    if settings is None:
        settings = Settings()

    app.config["SETTINGS"] = settings

    # Register routes
    from app.dashboard.routes import dashboard_bp
    app.register_blueprint(dashboard_bp)

    return app
