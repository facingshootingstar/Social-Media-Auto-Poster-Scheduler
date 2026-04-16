"""
Instagram posting integration using instagrapi.
Supports photo posts, carousel posts, and reels.
"""

import os
import time
from pathlib import Path
from app.platforms.base import BasePoster
from app.config import InstagramConfig


class InstagramPoster(BasePoster):
    """Post content to Instagram using the instagrapi library."""

    def __init__(self, config: InstagramConfig):
        super().__init__("instagram")
        self.config = config
        self.client = None
        self._session_file = os.path.join("credentials", "ig_session.json")

    def authenticate(self) -> bool:
        """Login to Instagram. Reuses session if available."""
        try:
            from instagrapi import Client

            if not self.config.is_configured:
                self.logger.error("Instagram credentials not configured.")
                return False

            self.client = Client()

            # Set realistic device settings to avoid detection
            self.client.delay_range = [2, 5]

            # Try to load existing session
            if os.path.exists(self._session_file):
                try:
                    self.client.load_settings(self._session_file)
                    self.client.login(self.config.username, self.config.password)
                    self.client.get_timeline_feed()  # Verify session works
                    self._authenticated = True
                    self.logger.info("Instagram session restored successfully.")
                    return True
                except Exception:
                    self.logger.warning("Saved session expired. Performing fresh login.")

            # Fresh login
            if self.config.totp_seed:
                self.client.totp_seed = self.config.totp_seed

            self.client.login(self.config.username, self.config.password)

            # Save session for future reuse
            self.client.dump_settings(self._session_file)

            self._authenticated = True
            self.logger.info(f"Instagram login successful for @{self.config.username}")
            return True

        except Exception as e:
            self.logger.error(f"Instagram authentication failed: {e}")
            return False

    def post_text(self, content: str) -> dict:
        """
        Instagram doesn't support text-only posts.
        This creates a story with text overlay as a fallback.
        """
        self.logger.warning(
            "Instagram does not support text-only feed posts. "
            "Please provide an image. Skipping."
        )
        return {
            "success": False,
            "post_id": "",
            "message": "Instagram requires an image for feed posts. Provide image_path in your post data.",
        }

    def post_with_media(self, content: str, media_path: str) -> dict:
        """Post a photo with caption to Instagram feed."""
        try:
            if not os.path.exists(media_path):
                return {
                    "success": False,
                    "post_id": "",
                    "message": f"Image file not found: {media_path}",
                }

            # Determine file type
            ext = Path(media_path).suffix.lower()

            if ext in (".mp4", ".mov", ".avi"):
                return self._post_reel(content, media_path)
            elif ext in (".jpg", ".jpeg", ".png", ".webp"):
                return self._post_photo(content, media_path)
            else:
                return {
                    "success": False,
                    "post_id": "",
                    "message": f"Unsupported media format: {ext}",
                }

        except Exception as e:
            self.logger.error(f"Instagram post failed: {e}")
            return {"success": False, "post_id": "", "message": str(e)}

    def _post_photo(self, caption: str, image_path: str) -> dict:
        """Upload a photo post."""
        try:
            media = self.client.photo_upload(
                path=Path(image_path),
                caption=caption,
            )
            media_id = media.pk
            media_code = media.code

            self.logger.info(f"Instagram photo posted. ID: {media_id}")
            return {
                "success": True,
                "post_id": str(media_id),
                "message": f"Instagram photo posted: https://www.instagram.com/p/{media_code}/",
            }

        except Exception as e:
            self.logger.error(f"Instagram photo upload failed: {e}")
            return {"success": False, "post_id": "", "message": str(e)}

    def _post_reel(self, caption: str, video_path: str) -> dict:
        """Upload a reel/video post."""
        try:
            media = self.client.clip_upload(
                path=Path(video_path),
                caption=caption,
            )
            media_id = media.pk
            media_code = media.code

            self.logger.info(f"Instagram reel posted. ID: {media_id}")
            return {
                "success": True,
                "post_id": str(media_id),
                "message": f"Instagram reel posted: https://www.instagram.com/reel/{media_code}/",
            }

        except Exception as e:
            self.logger.error(f"Instagram reel upload failed: {e}")
            return {"success": False, "post_id": "", "message": str(e)}

    def post_carousel(self, caption: str, media_paths: list) -> dict:
        """Post a carousel (album) of multiple images."""
        try:
            paths = [Path(p) for p in media_paths if os.path.exists(p)]
            if not paths:
                return {
                    "success": False,
                    "post_id": "",
                    "message": "No valid media files found for carousel.",
                }

            media = self.client.album_upload(
                paths=paths,
                caption=caption,
            )
            media_id = media.pk
            media_code = media.code

            self.logger.info(f"Instagram carousel posted. ID: {media_id}")
            return {
                "success": True,
                "post_id": str(media_id),
                "message": f"Instagram carousel posted: https://www.instagram.com/p/{media_code}/",
            }

        except Exception as e:
            self.logger.error(f"Instagram carousel upload failed: {e}")
            return {"success": False, "post_id": "", "message": str(e)}
