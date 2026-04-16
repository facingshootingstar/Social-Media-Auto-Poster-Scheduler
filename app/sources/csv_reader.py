"""
CSV file reader for loading scheduled post data.
Expected columns: id, content, platforms, scheduled_time, image_path, hashtags, status, link
"""

import os
import pandas as pd
from datetime import datetime
from typing import List, Optional
from app.models.post import Post
from app.utils.logger import setup_logger

logger = setup_logger(__name__)


class CSVSourceReader:
    """Read and manage posts from a CSV file."""

    REQUIRED_COLUMNS = ["content", "platforms"]
    OPTIONAL_COLUMNS = ["id", "scheduled_time", "image_path", "image_url",
                        "hashtags", "status", "link", "title"]

    def __init__(self, file_path: str):
        self.file_path = file_path
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"CSV file not found: {file_path}")
        logger.info(f"CSV source initialized: {file_path}")

    def _parse_dataframe(self, df: pd.DataFrame) -> List[Post]:
        """Convert DataFrame rows to Post objects."""
        posts = []
        for idx, row in df.iterrows():
            try:
                # Parse platforms
                platforms_raw = str(row.get("platforms", ""))
                platforms = [p.strip().lower() for p in platforms_raw.split(",") if p.strip()]

                # Parse scheduled time
                scheduled_time = None
                if pd.notna(row.get("scheduled_time")):
                    try:
                        scheduled_time = pd.to_datetime(row["scheduled_time"]).to_pydatetime()
                    except (ValueError, TypeError):
                        logger.warning(f"Row {idx}: Invalid scheduled_time format, skipping time.")

                post = Post(
                    id=int(row.get("id", idx + 1)),
                    content=str(row.get("content", "")),
                    platforms=platforms,
                    scheduled_time=scheduled_time,
                    image_path=str(row["image_path"]) if pd.notna(row.get("image_path")) else None,
                    image_url=str(row["image_url"]) if pd.notna(row.get("image_url")) else None,
                    hashtags=str(row["hashtags"]) if pd.notna(row.get("hashtags")) else None,
                    status=str(row.get("status", "pending")).lower(),
                    link=str(row["link"]) if pd.notna(row.get("link")) else None,
                    title=str(row["title"]) if pd.notna(row.get("title")) else None,
                )
                posts.append(post)

            except Exception as e:
                logger.error(f"Row {idx}: Failed to parse - {e}")
                continue

        return posts

    def read_all(self) -> List[Post]:
        """Read all posts from the CSV file."""
        try:
            df = pd.read_csv(self.file_path, encoding="utf-8")

            # Validate required columns
            missing = [c for c in self.REQUIRED_COLUMNS if c not in df.columns]
            if missing:
                raise ValueError(f"CSV missing required columns: {missing}")

            posts = self._parse_dataframe(df)
            logger.info(f"Loaded {len(posts)} posts from CSV.")
            return posts

        except Exception as e:
            logger.error(f"Failed to read CSV: {e}")
            raise

    def read_pending(self) -> List[Post]:
        """Read only posts with status 'pending' or 'scheduled' that are due."""
        posts = self.read_all()
        now = datetime.now()

        pending = []
        for post in posts:
            if post.status in ("pending", "scheduled"):
                if post.scheduled_time is None or post.scheduled_time <= now:
                    pending.append(post)

        logger.info(f"Found {len(pending)} pending/due posts.")
        return pending

    def mark_posted(self, posts: List[Post]):
        """Update the CSV file to mark posts as 'posted'."""
        try:
            df = pd.read_csv(self.file_path, encoding="utf-8")

            posted_ids = {p.id for p in posts}

            if "id" in df.columns:
                df.loc[df["id"].isin(posted_ids), "status"] = "posted"
            else:
                # Mark by index
                for post in posts:
                    if post.id - 1 < len(df):
                        df.loc[post.id - 1, "status"] = "posted"

            df.to_csv(self.file_path, index=False, encoding="utf-8")
            logger.info(f"Marked {len(posts)} posts as 'posted' in CSV.")

        except Exception as e:
            logger.error(f"Failed to update CSV status: {e}")
