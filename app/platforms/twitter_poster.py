"""
X/Twitter posting integration using Tweepy (API v2 with OAuth 1.0a).
"""

import tweepy
from app.platforms.base import BasePoster
from app.config import TwitterConfig


class TwitterPoster(BasePoster):
    """Post content to X/Twitter using the official API v2."""

    def __init__(self, config: TwitterConfig):
        super().__init__("twitter")
        self.config = config
        self.client = None
        self.api_v1 = None  # For media uploads (v1.1 endpoint)

    def authenticate(self) -> bool:
        """Authenticate with Twitter API v2 + v1.1 for media."""
        try:
            if not self.config.is_configured:
                self.logger.error("Twitter API credentials not configured.")
                return False

            # v2 client for posting tweets
            self.client = tweepy.Client(
                consumer_key=self.config.api_key,
                consumer_secret=self.config.api_secret,
                access_token=self.config.access_token,
                access_token_secret=self.config.access_token_secret,
            )

            # v1.1 API for media uploads (v2 doesn't support media upload directly)
            auth = tweepy.OAuth1UserHandler(
                self.config.api_key,
                self.config.api_secret,
                self.config.access_token,
                self.config.access_token_secret,
            )
            self.api_v1 = tweepy.API(auth)

            # Verify credentials
            self.client.get_me()
            self._authenticated = True
            self.logger.info("Twitter authentication successful.")
            return True

        except tweepy.TweepyException as e:
            self.logger.error(f"Twitter authentication failed: {e}")
            return False

    def post_text(self, content: str) -> dict:
        """Post a text-only tweet."""
        try:
            # Twitter/X has a 280-character limit (or 25,000 for Premium)
            if len(content) > 280:
                self.logger.warning(
                    f"Content exceeds 280 chars ({len(content)}). Truncating."
                )
                content = content[:277] + "..."

            response = self.client.create_tweet(text=content)
            tweet_id = response.data["id"]

            self.logger.info(f"Tweet posted successfully. ID: {tweet_id}")
            return {
                "success": True,
                "post_id": str(tweet_id),
                "message": f"Tweet posted: https://twitter.com/i/status/{tweet_id}",
            }

        except tweepy.TweepyException as e:
            self.logger.error(f"Failed to post tweet: {e}")
            return {
                "success": False,
                "post_id": "",
                "message": f"Twitter post failed: {str(e)}",
            }

    def post_with_media(self, content: str, media_path: str) -> dict:
        """Post a tweet with an image attachment."""
        try:
            # Upload media via v1.1 API
            media = self.api_v1.media_upload(filename=media_path)
            media_id = media.media_id

            # Truncate if needed
            if len(content) > 280:
                content = content[:277] + "..."

            # Post tweet with media via v2
            response = self.client.create_tweet(
                text=content,
                media_ids=[media_id],
            )
            tweet_id = response.data["id"]

            self.logger.info(f"Tweet with media posted. ID: {tweet_id}")
            return {
                "success": True,
                "post_id": str(tweet_id),
                "message": f"Tweet with image posted: https://twitter.com/i/status/{tweet_id}",
            }

        except tweepy.TweepyException as e:
            self.logger.error(f"Failed to post tweet with media: {e}")
            return {
                "success": False,
                "post_id": "",
                "message": f"Twitter media post failed: {str(e)}",
            }

    def post_thread(self, tweets: list) -> dict:
        """Post a thread of tweets (reply chain)."""
        try:
            posted_ids = []
            reply_to = None

            for i, tweet_text in enumerate(tweets):
                if len(tweet_text) > 280:
                    tweet_text = tweet_text[:277] + "..."

                kwargs = {"text": tweet_text}
                if reply_to:
                    kwargs["in_reply_to_tweet_id"] = reply_to

                response = self.client.create_tweet(**kwargs)
                tweet_id = response.data["id"]
                posted_ids.append(str(tweet_id))
                reply_to = tweet_id

                self.logger.info(f"Thread tweet {i + 1}/{len(tweets)} posted. ID: {tweet_id}")

            return {
                "success": True,
                "post_id": ",".join(posted_ids),
                "message": f"Thread of {len(tweets)} tweets posted successfully.",
            }

        except tweepy.TweepyException as e:
            self.logger.error(f"Failed to post thread: {e}")
            return {
                "success": False,
                "post_id": "",
                "message": f"Thread posting failed at tweet {len(posted_ids) + 1}: {str(e)}",
            }
