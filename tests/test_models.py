"""
Unit tests for data models.
"""

import os
import json
import tempfile
import pytest
from datetime import datetime
from app.models.post import Post, PostHistory


class TestPost:
    """Tests for the Post data model."""

    def test_create_post(self):
        post = Post(
            id=1,
            content="Hello world!",
            platforms=["twitter", "linkedin"],
        )
        assert post.id == 1
        assert post.content == "Hello world!"
        assert post.platforms == ["twitter", "linkedin"]
        assert post.status == "pending"
        assert post.image_path is None

    def test_full_content_with_hashtags(self):
        post = Post(
            id=1,
            content="Check this out",
            platforms=["twitter"],
            hashtags="#Python #Automation",
            link="https://example.com",
        )
        full = post.full_content
        assert "Check this out" in full
        assert "#Python #Automation" in full
        assert "https://example.com" in full

    def test_full_content_without_extras(self):
        post = Post(id=1, content="Simple post", platforms=["twitter"])
        assert post.full_content == "Simple post"

    def test_to_dict(self):
        post = Post(
            id=1,
            content="Test",
            platforms=["twitter"],
            scheduled_time=datetime(2026, 4, 15, 10, 0, 0),
        )
        data = post.to_dict()
        assert data["id"] == 1
        assert data["content"] == "Test"
        assert data["scheduled_time"] == "2026-04-15T10:00:00"

    def test_from_dict(self):
        data = {
            "id": 5,
            "content": "From dict",
            "platforms": "twitter,linkedin",
            "scheduled_time": "2026-04-15T12:00:00",
            "status": "scheduled",
        }
        post = Post.from_dict(data)
        assert post.id == 5
        assert post.platforms == ["twitter", "linkedin"]
        assert post.scheduled_time == datetime(2026, 4, 15, 12, 0, 0)

    def test_from_dict_invalid_time(self):
        data = {
            "id": 1,
            "content": "Test",
            "platforms": ["twitter"],
            "scheduled_time": "not-a-date",
        }
        post = Post.from_dict(data)
        assert post.scheduled_time is None


class TestPostHistory:
    """Tests for PostHistory persistence."""

    def setup_method(self):
        self.temp_dir = tempfile.mkdtemp()
        self.history_file = os.path.join(self.temp_dir, "test_history.json")
        self.history = PostHistory(self.history_file)

    def test_empty_history(self):
        records = self.history.get_all()
        assert records == []

    def test_add_record(self):
        self.history.add_record("twitter", "Test post", True, post_id="123")
        records = self.history.get_all()
        assert len(records) == 1
        assert records[0]["platform"] == "twitter"
        assert records[0]["success"] is True
        assert records[0]["post_id"] == "123"

    def test_add_multiple_records(self):
        self.history.add_record("twitter", "Post 1", True)
        self.history.add_record("linkedin", "Post 2", False, error="Auth failed")
        self.history.add_record("instagram", "Post 3", True)

        records = self.history.get_all()
        assert len(records) == 3

    def test_get_stats(self):
        self.history.add_record("twitter", "Success", True)
        self.history.add_record("twitter", "Fail", False)
        self.history.add_record("linkedin", "Success", True)

        stats = self.history.get_stats()
        assert stats["total_posts"] == 3
        assert stats["successful"] == 2
        assert stats["failed"] == 1
        assert stats["success_rate"] == 66.7

    def test_stats_empty(self):
        stats = self.history.get_stats()
        assert stats["total_posts"] == 0
        assert stats["success_rate"] == 0

    def test_get_all_with_limit(self):
        for i in range(10):
            self.history.add_record("twitter", f"Post {i}", True)

        records = self.history.get_all(limit=5)
        assert len(records) == 5

    def test_history_persistence(self):
        self.history.add_record("twitter", "Persisted", True)

        # Create new instance with same file
        history2 = PostHistory(self.history_file)
        records = history2.get_all()
        assert len(records) == 1
        assert records[0]["content"] == "Persisted"
