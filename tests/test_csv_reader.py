"""
Unit tests for CSV source reader.
"""

import os
import tempfile
import pytest
import pandas as pd
from datetime import datetime, timedelta
from app.sources.csv_reader import CSVSourceReader


@pytest.fixture
def sample_csv(tmp_path):
    """Create a temporary CSV file for testing."""
    csv_path = tmp_path / "test_posts.csv"
    df = pd.DataFrame([
        {
            "id": 1,
            "content": "Test post one",
            "platforms": "twitter",
            "scheduled_time": "2026-04-15 10:00:00",
            "image_path": "",
            "hashtags": "#test",
            "status": "pending",
            "link": "",
        },
        {
            "id": 2,
            "content": "Test post two",
            "platforms": "twitter,linkedin",
            "scheduled_time": "",
            "image_path": "",
            "hashtags": "",
            "status": "pending",
            "link": "https://example.com",
        },
        {
            "id": 3,
            "content": "Already posted",
            "platforms": "instagram",
            "scheduled_time": "",
            "image_path": "",
            "hashtags": "",
            "status": "posted",
            "link": "",
        },
    ])
    df.to_csv(csv_path, index=False)
    return str(csv_path)


@pytest.fixture
def future_csv(tmp_path):
    """Create a CSV with future-dated posts."""
    csv_path = tmp_path / "future_posts.csv"
    future = (datetime.now() + timedelta(days=7)).strftime("%Y-%m-%d %H:%M:%S")
    df = pd.DataFrame([
        {
            "id": 1,
            "content": "Future post",
            "platforms": "twitter",
            "scheduled_time": future,
            "image_path": "",
            "hashtags": "",
            "status": "scheduled",
            "link": "",
        },
    ])
    df.to_csv(csv_path, index=False)
    return str(csv_path)


class TestCSVSourceReader:

    def test_file_not_found(self):
        with pytest.raises(FileNotFoundError):
            CSVSourceReader("nonexistent.csv")

    def test_read_all(self, sample_csv):
        reader = CSVSourceReader(sample_csv)
        posts = reader.read_all()
        assert len(posts) == 3
        assert posts[0].content == "Test post one"
        assert posts[1].platforms == ["twitter", "linkedin"]

    def test_read_pending(self, sample_csv):
        reader = CSVSourceReader(sample_csv)
        pending = reader.read_pending()
        # Post 1 (past schedule) and Post 2 (no schedule = immediate) should be pending
        # Post 3 is "posted" so excluded
        assert len(pending) == 2
        assert all(p.status == "pending" for p in pending)

    def test_future_not_pending(self, future_csv):
        reader = CSVSourceReader(future_csv)
        pending = reader.read_pending()
        assert len(pending) == 0  # Future-dated, not yet due

    def test_mark_posted(self, sample_csv):
        reader = CSVSourceReader(sample_csv)
        posts = reader.read_pending()
        reader.mark_posted(posts)

        # Re-read and verify status updated
        reader2 = CSVSourceReader(sample_csv)
        updated = reader2.read_all()
        for post in updated:
            if post.id in {1, 2}:
                assert post.status == "posted"

    def test_hashtags_parsed(self, sample_csv):
        reader = CSVSourceReader(sample_csv)
        posts = reader.read_all()
        assert posts[0].hashtags == "#test"

    def test_link_parsed(self, sample_csv):
        reader = CSVSourceReader(sample_csv)
        posts = reader.read_all()
        assert posts[1].link == "https://example.com"

    def test_missing_required_columns(self, tmp_path):
        csv_path = tmp_path / "bad.csv"
        pd.DataFrame([{"title": "No content column"}]).to_csv(csv_path, index=False)

        reader = CSVSourceReader(str(csv_path))
        with pytest.raises(ValueError, match="missing required columns"):
            reader.read_all()
