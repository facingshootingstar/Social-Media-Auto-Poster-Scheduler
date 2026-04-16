"""
Abstract base class for all platform posters.
"""

from abc import ABC, abstractmethod
from typing import Optional
from app.models.post import Post
from app.utils.logger import setup_logger


class BasePoster(ABC):
    """Base class that all platform posters must implement."""

    def __init__(self, platform_name: str):
        self.platform_name = platform_name
        self.logger = setup_logger(f"platform.{platform_name}")
        self._authenticated = False

    @abstractmethod
    def authenticate(self) -> bool:
        """Authenticate with the platform API. Returns True on success."""
        pass

    @abstractmethod
    def post_text(self, content: str) -> dict:
        """
        Post text-only content.
        Returns: {"success": bool, "post_id": str, "message": str}
        """
        pass

    @abstractmethod
    def post_with_media(self, content: str, media_path: str) -> dict:
        """
        Post content with an image/media attachment.
        Returns: {"success": bool, "post_id": str, "message": str}
        """
        pass

    def publish(self, post: Post) -> dict:
        """
        Universal publish method. Handles auth check, media detection, and error handling.
        """
        try:
            if not self._authenticated:
                if not self.authenticate():
                    return {
                        "success": False,
                        "post_id": "",
                        "message": f"Authentication failed for {self.platform_name}"
                    }

            content = post.full_content

            if post.image_path:
                self.logger.info(f"Posting with media to {self.platform_name}")
                return self.post_with_media(content, post.image_path)
            else:
                self.logger.info(f"Posting text to {self.platform_name}")
                return self.post_text(content)

        except Exception as e:
            self.logger.error(f"Failed to post to {self.platform_name}: {e}")
            return {
                "success": False,
                "post_id": "",
                "message": f"Error: {str(e)}"
            }

    @property
    def is_authenticated(self) -> bool:
        return self._authenticated
