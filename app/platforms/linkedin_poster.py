"""
LinkedIn posting integration using the REST API v2 (OAuth 2.0).
Uses the Community Management API / Share API.
"""

import os
import requests
from app.platforms.base import BasePoster
from app.config import LinkedInConfig


class LinkedInPoster(BasePoster):
    """Post content to LinkedIn using the official REST API."""

    BASE_URL = "https://api.linkedin.com/v2"
    POSTS_URL = "https://api.linkedin.com/rest/posts"

    def __init__(self, config: LinkedInConfig):
        super().__init__("linkedin")
        self.config = config
        self.headers = {}
        self.person_urn = ""

    def authenticate(self) -> bool:
        """Verify LinkedIn access token and set up headers."""
        try:
            if not self.config.is_configured:
                self.logger.error("LinkedIn API credentials not configured.")
                return False

            self.headers = {
                "Authorization": f"Bearer {self.config.access_token}",
                "Content-Type": "application/json",
                "X-Restli-Protocol-Version": "2.0.0",
                "LinkedIn-Version": "202401",
            }

            self.person_urn = self.config.person_urn
            if not self.person_urn.startswith("urn:li:person:"):
                self.person_urn = f"urn:li:person:{self.person_urn}"

            # Verify token by fetching profile
            response = requests.get(
                f"{self.BASE_URL}/userinfo",
                headers=self.headers,
                timeout=10,
            )

            if response.status_code == 200:
                self._authenticated = True
                user_data = response.json()
                self.logger.info(
                    f"LinkedIn auth successful. User: {user_data.get('name', 'Unknown')}"
                )
                return True
            else:
                self.logger.error(
                    f"LinkedIn auth failed: {response.status_code} - {response.text}"
                )
                return False

        except requests.RequestException as e:
            self.logger.error(f"LinkedIn authentication error: {e}")
            return False

    def post_text(self, content: str) -> dict:
        """Create a text-only LinkedIn post."""
        try:
            payload = {
                "author": self.person_urn,
                "commentary": content,
                "visibility": "PUBLIC",
                "distribution": {
                    "feedDistribution": "MAIN_FEED",
                    "targetEntities": [],
                    "thirdPartyDistributionChannels": [],
                },
                "lifecycleState": "PUBLISHED",
                "isReshareDisabledByAuthor": False,
            }

            response = requests.post(
                self.POSTS_URL,
                headers=self.headers,
                json=payload,
                timeout=30,
            )

            if response.status_code in (200, 201):
                post_id = response.headers.get("x-restli-id", "unknown")
                self.logger.info(f"LinkedIn post published. ID: {post_id}")
                return {
                    "success": True,
                    "post_id": str(post_id),
                    "message": f"LinkedIn post published successfully. ID: {post_id}",
                }
            else:
                error_msg = response.json().get("message", response.text)
                self.logger.error(f"LinkedIn post failed: {response.status_code} - {error_msg}")
                return {
                    "success": False,
                    "post_id": "",
                    "message": f"LinkedIn post failed ({response.status_code}): {error_msg}",
                }

        except requests.RequestException as e:
            self.logger.error(f"LinkedIn post error: {e}")
            return {"success": False, "post_id": "", "message": str(e)}

    def post_with_media(self, content: str, media_path: str) -> dict:
        """Create a LinkedIn post with an image attachment."""
        try:
            # Step 1: Register image upload
            register_payload = {
                "initializeUploadRequest": {
                    "owner": self.person_urn,
                }
            }

            reg_response = requests.post(
                f"{self.BASE_URL}/images?action=initializeUpload",
                headers=self.headers,
                json=register_payload,
                timeout=30,
            )

            if reg_response.status_code not in (200, 201):
                return {
                    "success": False,
                    "post_id": "",
                    "message": f"Image upload registration failed: {reg_response.text}",
                }

            upload_data = reg_response.json()["value"]
            upload_url = upload_data["uploadUrl"]
            image_urn = upload_data["image"]

            # Step 2: Upload the image binary
            with open(media_path, "rb") as img_file:
                upload_headers = {
                    "Authorization": f"Bearer {self.config.access_token}",
                }
                upload_response = requests.put(
                    upload_url,
                    headers=upload_headers,
                    data=img_file,
                    timeout=60,
                )

            if upload_response.status_code not in (200, 201):
                return {
                    "success": False,
                    "post_id": "",
                    "message": f"Image upload failed: {upload_response.text}",
                }

            # Step 3: Create the post with the image
            payload = {
                "author": self.person_urn,
                "commentary": content,
                "visibility": "PUBLIC",
                "distribution": {
                    "feedDistribution": "MAIN_FEED",
                    "targetEntities": [],
                    "thirdPartyDistributionChannels": [],
                },
                "content": {
                    "media": {
                        "title": "Image",
                        "id": image_urn,
                    }
                },
                "lifecycleState": "PUBLISHED",
                "isReshareDisabledByAuthor": False,
            }

            response = requests.post(
                self.POSTS_URL,
                headers=self.headers,
                json=payload,
                timeout=30,
            )

            if response.status_code in (200, 201):
                post_id = response.headers.get("x-restli-id", "unknown")
                self.logger.info(f"LinkedIn image post published. ID: {post_id}")
                return {
                    "success": True,
                    "post_id": str(post_id),
                    "message": f"LinkedIn image post published. ID: {post_id}",
                }
            else:
                error_msg = response.json().get("message", response.text)
                return {
                    "success": False,
                    "post_id": "",
                    "message": f"LinkedIn image post failed: {error_msg}",
                }

        except (requests.RequestException, FileNotFoundError) as e:
            self.logger.error(f"LinkedIn media post error: {e}")
            return {"success": False, "post_id": "", "message": str(e)}
