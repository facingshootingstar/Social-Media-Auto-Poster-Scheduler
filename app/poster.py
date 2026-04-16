"""
Post manager — orchestrates publishing to multiple platforms.
Handles image downloading, retry logic, and history tracking.
"""

import time
from typing import List, Dict
from app.config import Settings
from app.models.post import Post, PostHistory
from app.platforms.twitter_poster import TwitterPoster
from app.platforms.linkedin_poster import LinkedInPoster
from app.platforms.instagram_poster import InstagramPoster
from app.utils.image_handler import ImageHandler
from app.utils.logger import setup_logger

logger = setup_logger(__name__)


class PostManager:
    """Manages the publishing workflow across all platforms."""

    def __init__(self, settings: Settings):
        self.settings = settings
        self.history = PostHistory(settings.history_file)
        self.image_handler = ImageHandler(settings.media_dir)

        # Initialize platform posters
        self._posters = {
            "twitter": TwitterPoster(settings.twitter),
            "linkedin": LinkedInPoster(settings.linkedin),
            "instagram": InstagramPoster(settings.instagram),
        }

    def _get_poster(self, platform: str):
        """Get the poster instance for a platform."""
        platform = platform.lower().strip()
        aliases = {
            "x": "twitter",
            "x/twitter": "twitter",
            "tw": "twitter",
            "li": "linkedin",
            "ig": "instagram",
            "insta": "instagram",
        }
        platform = aliases.get(platform, platform)
        return self._posters.get(platform), platform

    def _resolve_image(self, post: Post) -> str:
        """Download image from URL if needed, return local path."""
        if post.image_path and __import__("os").path.exists(post.image_path):
            return post.image_path

        if post.image_url:
            try:
                local_path = self.image_handler.download_image(post.image_url)
                post.image_path = local_path
                return local_path
            except Exception as e:
                logger.error(f"Failed to download image: {e}")

        return post.image_path

    def publish(self, post: Post, platforms: List[str] = None) -> Dict[str, dict]:
        """
        Publish a post to specified platforms with retry logic.
        Returns dict of {platform: result_dict}.
        """
        target_platforms = platforms or post.platforms
        results = {}

        # Resolve image if needed
        if post.image_url or post.image_path:
            self._resolve_image(post)

        for platform_name in target_platforms:
            poster, normalized_name = self._get_poster(platform_name)

            if poster is None:
                result = {
                    "success": False,
                    "post_id": "",
                    "message": f"Unknown platform: {platform_name}",
                }
                results[platform_name] = result
                continue

            # Check if platform is configured
            config_status = self.settings.get_platform_status()
            if not config_status.get(normalized_name, False):
                result = {
                    "success": False,
                    "post_id": "",
                    "message": f"{normalized_name} is not configured. Check your .env file.",
                }
                results[platform_name] = result
                self.history.add_record(
                    normalized_name, post.content, False,
                    error="Platform not configured"
                )
                continue

            # Attempt posting with retries
            result = self._post_with_retry(poster, post, normalized_name)
            results[platform_name] = result

            # Record to history
            self.history.add_record(
                normalized_name,
                post.content,
                result["success"],
                post_id=result.get("post_id", ""),
                error=result.get("message", "") if not result["success"] else "",
            )

        return results

    def _post_with_retry(self, poster, post: Post, platform_name: str) -> dict:
        """Attempt to post with configurable retry logic."""
        max_retries = self.settings.scheduler.retry_attempts
        delay = self.settings.scheduler.retry_delay_seconds

        for attempt in range(1, max_retries + 1):
            logger.info(
                f"Posting to {platform_name} (attempt {attempt}/{max_retries})"
            )

            result = poster.publish(post)

            if result["success"]:
                logger.info(f"✅ Successfully posted to {platform_name}")
                return result

            if attempt < max_retries:
                logger.warning(
                    f"Attempt {attempt} failed for {platform_name}. "
                    f"Retrying in {delay}s... Error: {result['message']}"
                )
                time.sleep(delay)

        logger.error(
            f"❌ All {max_retries} attempts failed for {platform_name}. "
            f"Last error: {result['message']}"
        )
        return result

    def publish_batch(self, posts: List[Post], platforms: List[str] = None) -> List[dict]:
        """Publish multiple posts sequentially."""
        all_results = []

        for i, post in enumerate(posts, 1):
            logger.info(f"Publishing post {i}/{len(posts)}: {post.content[:50]}...")
            result = self.publish(post, platforms)
            all_results.append({
                "post_id": post.id,
                "content_preview": post.content[:80],
                "results": result,
            })

            # Small delay between posts to avoid rate limits
            if i < len(posts):
                time.sleep(2)

        return all_results
