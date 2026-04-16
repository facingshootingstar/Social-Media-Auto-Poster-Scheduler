"""
Unit tests for the Flask web dashboard.
"""

import pytest
from app.config import Settings
from app.dashboard import create_app


@pytest.fixture
def client():
    """Create a Flask test client."""
    settings = Settings()
    app = create_app(settings)
    app.config["TESTING"] = True
    with app.test_client() as client:
        yield client


class TestDashboard:
    """Tests for dashboard routes."""

    def test_index_page(self, client):
        response = client.get("/")
        assert response.status_code == 200
        assert b"Dashboard" in response.data or b"dashboard" in response.data

    def test_history_page(self, client):
        response = client.get("/history")
        assert response.status_code == 200

    def test_schedule_page(self, client):
        response = client.get("/schedule")
        assert response.status_code == 200

    def test_api_stats(self, client):
        response = client.get("/api/stats")
        assert response.status_code == 200
        data = response.get_json()
        assert "total_posts" in data
        assert "success_rate" in data

    def test_api_history(self, client):
        response = client.get("/api/history")
        assert response.status_code == 200
        data = response.get_json()
        assert isinstance(data, list)

    def test_api_platforms(self, client):
        response = client.get("/api/platforms")
        assert response.status_code == 200
        data = response.get_json()
        assert "twitter" in data
        assert "linkedin" in data
        assert "instagram" in data

    def test_api_health(self, client):
        response = client.get("/api/health")
        assert response.status_code == 200
        data = response.get_json()
        assert data["status"] == "healthy"
