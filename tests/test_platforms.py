"""
Unit tests for platform posters.
Tests use mocking to avoid real API calls.
"""

import pytest
from unittest.mock import MagicMock, patch
from app.models.post import Post
from app.config import TwitterConfig, LinkedInConfig, InstagramConfig
from app.platforms.twitter_poster import TwitterPoster
from app.platforms.linkedin_poster import LinkedInPoster
from app.platforms.instagram_poster import InstagramPoster


class TestTwitterPoster:
    """Tests for X/Twitter integration."""

    def setup_method(self):
        self.config = TwitterConfig()
        self.config.api_key = "test_key"
        self.config.api_secret = "test_secret"
        self.config.access_token = "test_token"
        self.config.access_token_secret = "test_token_secret"
        self.poster = TwitterPoster(self.config)

    def test_config_check(self):
        assert self.config.is_configured is True

    def test_empty_config(self):
        empty = TwitterConfig()
        empty.api_key = ""
        assert empty.is_configured is False

    @patch("app.platforms.twitter_poster.tweepy")
    def test_authenticate_success(self, mock_tweepy):
        mock_client = MagicMock()
        mock_client.get_me.return_value = MagicMock()
        mock_tweepy.Client.return_value = mock_client
        mock_tweepy.OAuth1UserHandler.return_value = MagicMock()
        mock_tweepy.API.return_value = MagicMock()

        result = self.poster.authenticate()
        assert result is True
        assert self.poster.is_authenticated is True

    @patch("app.platforms.twitter_poster.tweepy")
    def test_post_text(self, mock_tweepy):
        mock_client = MagicMock()
        mock_client.create_tweet.return_value = MagicMock(
            data={"id": "123456789"}
        )
        self.poster.client = mock_client
        self.poster._authenticated = True

        result = self.poster.post_text("Hello Twitter!")
        assert result["success"] is True
        assert result["post_id"] == "123456789"

    def test_publish_not_authenticated(self):
        post = Post(id=1, content="Test", platforms=["twitter"])
        self.poster.config.api_key = ""
        result = self.poster.publish(post)
        assert result["success"] is False


class TestLinkedInPoster:
    """Tests for LinkedIn integration."""

    def setup_method(self):
        self.config = LinkedInConfig()
        self.config.access_token = "test_token"
        self.config.person_urn = "test_urn_123"
        self.poster = LinkedInPoster(self.config)

    def test_config_check(self):
        assert self.config.is_configured is True

    def test_empty_config(self):
        empty = LinkedInConfig()
        empty.access_token = ""
        assert empty.is_configured is False

    @patch("app.platforms.linkedin_poster.requests")
    def test_authenticate_success(self, mock_requests):
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"name": "Test User"}
        mock_requests.get.return_value = mock_response

        result = self.poster.authenticate()
        assert result is True

    @patch("app.platforms.linkedin_poster.requests")
    def test_post_text_success(self, mock_requests):
        mock_response = MagicMock()
        mock_response.status_code = 201
        mock_response.headers = {"x-restli-id": "post-id-456"}
        mock_requests.post.return_value = mock_response

        self.poster._authenticated = True
        self.poster.person_urn = "urn:li:person:test"
        self.poster.headers = {"Authorization": "Bearer test"}

        result = self.poster.post_text("Hello LinkedIn!")
        assert result["success"] is True

    @patch("app.platforms.linkedin_poster.requests")
    def test_post_text_failure(self, mock_requests):
        mock_response = MagicMock()
        mock_response.status_code = 403
        mock_response.json.return_value = {"message": "Forbidden"}
        mock_response.text = "Forbidden"
        mock_requests.post.return_value = mock_response

        self.poster._authenticated = True
        self.poster.person_urn = "urn:li:person:test"
        self.poster.headers = {"Authorization": "Bearer test"}

        result = self.poster.post_text("Should fail")
        assert result["success"] is False


class TestInstagramPoster:
    """Tests for Instagram integration."""

    def setup_method(self):
        self.config = InstagramConfig()
        self.config.username = "test_user"
        self.config.password = "test_pass"
        self.poster = InstagramPoster(self.config)

    def test_config_check(self):
        assert self.config.is_configured is True

    def test_text_only_not_supported(self):
        self.poster._authenticated = True
        result = self.poster.post_text("Text only post")
        assert result["success"] is False
        assert "requires an image" in result["message"]

    def test_media_file_not_found(self):
        self.poster._authenticated = True
        self.poster.client = MagicMock()
        result = self.poster.post_with_media("Caption", "/nonexistent/image.jpg")
        assert result["success"] is False
