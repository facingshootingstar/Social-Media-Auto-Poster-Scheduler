"""
Configuration management using environment variables and .env file.
"""

import os
from dataclasses import dataclass, field
from typing import Optional
from dotenv import load_dotenv

load_dotenv()


@dataclass
class TwitterConfig:
    """X/Twitter API credentials (API v2 with OAuth 1.0a User Context)."""
    api_key: str = ""
    api_secret: str = ""
    access_token: str = ""
    access_token_secret: str = ""
    bearer_token: str = ""

    def __post_init__(self):
        self.api_key = os.getenv("TWITTER_API_KEY", "")
        self.api_secret = os.getenv("TWITTER_API_SECRET", "")
        self.access_token = os.getenv("TWITTER_ACCESS_TOKEN", "")
        self.access_token_secret = os.getenv("TWITTER_ACCESS_TOKEN_SECRET", "")
        self.bearer_token = os.getenv("TWITTER_BEARER_TOKEN", "")

    @property
    def is_configured(self) -> bool:
        return all([self.api_key, self.api_secret,
                    self.access_token, self.access_token_secret])


@dataclass
class LinkedInConfig:
    """LinkedIn API credentials (OAuth 2.0)."""
    client_id: str = ""
    client_secret: str = ""
    access_token: str = ""
    person_urn: str = ""

    def __post_init__(self):
        self.client_id = os.getenv("LINKEDIN_CLIENT_ID", "")
        self.client_secret = os.getenv("LINKEDIN_CLIENT_SECRET", "")
        self.access_token = os.getenv("LINKEDIN_ACCESS_TOKEN", "")
        self.person_urn = os.getenv("LINKEDIN_PERSON_URN", "")

    @property
    def is_configured(self) -> bool:
        return all([self.access_token, self.person_urn])


@dataclass
class InstagramConfig:
    """Instagram credentials (via instagrapi)."""
    username: str = ""
    password: str = ""
    totp_seed: Optional[str] = None

    def __post_init__(self):
        self.username = os.getenv("INSTAGRAM_USERNAME", "")
        self.password = os.getenv("INSTAGRAM_PASSWORD", "")
        self.totp_seed = os.getenv("INSTAGRAM_TOTP_SEED", None)

    @property
    def is_configured(self) -> bool:
        return all([self.username, self.password])


@dataclass
class GoogleSheetsConfig:
    """Google Sheets API credentials."""
    credentials_file: str = ""
    default_sheet_id: str = ""

    def __post_init__(self):
        self.credentials_file = os.getenv(
            "GOOGLE_SHEETS_CREDENTIALS",
            os.path.join("credentials", "google_service_account.json")
        )
        self.default_sheet_id = os.getenv("GOOGLE_SHEET_ID", "")

    @property
    def is_configured(self) -> bool:
        return os.path.exists(self.credentials_file) and bool(self.default_sheet_id)


@dataclass
class SchedulerConfig:
    """Scheduler settings."""
    check_interval_minutes: int = 5
    retry_attempts: int = 3
    retry_delay_seconds: int = 60
    timezone: str = "UTC"

    def __post_init__(self):
        self.check_interval_minutes = int(os.getenv("SCHEDULER_INTERVAL_MINUTES", "5"))
        self.retry_attempts = int(os.getenv("SCHEDULER_RETRY_ATTEMPTS", "3"))
        self.retry_delay_seconds = int(os.getenv("SCHEDULER_RETRY_DELAY_SECONDS", "60"))
        self.timezone = os.getenv("SCHEDULER_TIMEZONE", "UTC")


@dataclass
class Settings:
    """Master settings container."""
    twitter: TwitterConfig = field(default_factory=TwitterConfig)
    linkedin: LinkedInConfig = field(default_factory=LinkedInConfig)
    instagram: InstagramConfig = field(default_factory=InstagramConfig)
    google_sheets: GoogleSheetsConfig = field(default_factory=GoogleSheetsConfig)
    scheduler: SchedulerConfig = field(default_factory=SchedulerConfig)

    # Paths
    data_dir: str = "data"
    logs_dir: str = "logs"
    history_file: str = os.path.join("data", "post_history.json")
    media_dir: str = os.path.join("data", "media")

    def __post_init__(self):
        os.makedirs(self.data_dir, exist_ok=True)
        os.makedirs(self.logs_dir, exist_ok=True)
        os.makedirs(self.media_dir, exist_ok=True)
        os.makedirs("credentials", exist_ok=True)

    def get_platform_status(self) -> dict:
        """Return configuration status for all platforms."""
        return {
            "twitter": self.twitter.is_configured,
            "linkedin": self.linkedin.is_configured,
            "instagram": self.instagram.is_configured,
            "google_sheets": self.google_sheets.is_configured,
        }
