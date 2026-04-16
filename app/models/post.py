"""
Post data model and history tracker.
"""

import json
import os
from dataclasses import dataclass, field, asdict
from datetime import datetime
from typing import List, Optional


@dataclass
class Post:
    """Represents a social media post."""
    id: int
    content: str
    platforms: List[str]
    scheduled_time: Optional[datetime] = None
    image_url: Optional[str] = None
    image_path: Optional[str] = None
    hashtags: Optional[str] = None
    status: str = "pending"  # pending, scheduled, posted, failed
    link: Optional[str] = None
    title: Optional[str] = None

    @property
    def full_content(self) -> str:
        """Build the full post content with hashtags."""
        parts = [self.content]
        if self.link:
            parts.append(f"\n{self.link}")
        if self.hashtags:
            parts.append(f"\n{self.hashtags}")
        return "\n".join(parts)

    def to_dict(self) -> dict:
        """Serialize post data to dict."""
        data = asdict(self)
        if self.scheduled_time:
            data["scheduled_time"] = self.scheduled_time.isoformat()
        return data

    @classmethod
    def from_dict(cls, data: dict) -> "Post":
        """Create Post from dictionary."""
        if data.get("scheduled_time") and isinstance(data["scheduled_time"], str):
            try:
                data["scheduled_time"] = datetime.fromisoformat(data["scheduled_time"])
            except (ValueError, TypeError):
                data["scheduled_time"] = None
        if isinstance(data.get("platforms"), str):
            data["platforms"] = [p.strip() for p in data["platforms"].split(",")]
        return cls(**data)


class PostHistory:
    """Manages post history persistence."""

    def __init__(self, history_file: str = os.path.join("data", "post_history.json")):
        self.history_file = history_file
        os.makedirs(os.path.dirname(history_file), exist_ok=True)
        if not os.path.exists(history_file):
            self._save([])

    def _load(self) -> list:
        """Load history from file."""
        try:
            with open(self.history_file, "r", encoding="utf-8") as f:
                return json.load(f)
        except (json.JSONDecodeError, FileNotFoundError):
            return []

    def _save(self, records: list):
        """Save history to file."""
        with open(self.history_file, "w", encoding="utf-8") as f:
            json.dump(records, f, indent=2, ensure_ascii=False, default=str)

    def add_record(self, platform: str, content: str, success: bool,
                   post_id: str = "", error: str = ""):
        """Add a post record to history."""
        records = self._load()
        records.append({
            "timestamp": datetime.now().isoformat(),
            "platform": platform,
            "content": content[:200],
            "success": success,
            "post_id": post_id,
            "error": error,
        })
        self._save(records)

    def get_all(self, limit: int = 50) -> list:
        """Get recent history records."""
        records = self._load()
        return sorted(records, key=lambda x: x.get("timestamp", ""), reverse=True)[:limit]

    def get_stats(self) -> dict:
        """Get posting statistics."""
        records = self._load()
        total = len(records)
        success = sum(1 for r in records if r.get("success"))
        failed = total - success

        platform_stats = {}
        for r in records:
            p = r.get("platform", "unknown")
            if p not in platform_stats:
                platform_stats[p] = {"total": 0, "success": 0, "failed": 0}
            platform_stats[p]["total"] += 1
            if r.get("success"):
                platform_stats[p]["success"] += 1
            else:
                platform_stats[p]["failed"] += 1

        return {
            "total_posts": total,
            "successful": success,
            "failed": failed,
            "success_rate": round((success / total * 100) if total > 0 else 0, 1),
            "by_platform": platform_stats,
        }
