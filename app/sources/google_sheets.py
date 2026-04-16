"""
Google Sheets reader for loading scheduled post data.
Uses gspread with a service account for authentication.

Expected sheet columns:
id | content | platforms | scheduled_time | image_path | hashtags | status | link
"""

import gspread
from datetime import datetime
from typing import List, Optional
from app.models.post import Post
from app.config import Settings
from app.utils.logger import setup_logger

logger = setup_logger(__name__)


class GoogleSheetsReader:
    """Read and manage posts from a Google Spreadsheet."""

    def __init__(self, settings: Settings, sheet_id: Optional[str] = None):
        self.settings = settings
        self.sheet_id = sheet_id or settings.google_sheets.default_sheet_id
        self.gc = None
        self.sheet = None
        self.worksheet = None
        self._connect()

    def _connect(self):
        """Authenticate and connect to the Google Sheet."""
        try:
            creds_file = self.settings.google_sheets.credentials_file
            self.gc = gspread.service_account(filename=creds_file)
            self.sheet = self.gc.open_by_key(self.sheet_id)
            self.worksheet = self.sheet.sheet1  # Default to first worksheet
            logger.info(f"Connected to Google Sheet: {self.sheet.title}")
        except FileNotFoundError:
            logger.error(
                f"Google credentials file not found: {creds_file}. "
                "Please place your service account JSON in the credentials/ folder."
            )
            raise
        except gspread.exceptions.SpreadsheetNotFound:
            logger.error(
                f"Google Sheet not found with ID: {self.sheet_id}. "
                "Make sure the sheet is shared with the service account email."
            )
            raise
        except Exception as e:
            logger.error(f"Failed to connect to Google Sheets: {e}")
            raise

    def _row_to_post(self, row: dict, idx: int) -> Optional[Post]:
        """Convert a sheet row (dict) to a Post object."""
        try:
            content = row.get("content", "").strip()
            if not content:
                return None

            platforms_raw = row.get("platforms", "")
            platforms = [p.strip().lower() for p in platforms_raw.split(",") if p.strip()]
            if not platforms:
                return None

            # Parse scheduled time
            scheduled_time = None
            time_str = row.get("scheduled_time", "").strip()
            if time_str:
                for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%m/%d/%Y %H:%M",
                            "%d/%m/%Y %H:%M:%S", "%Y-%m-%dT%H:%M:%S"):
                    try:
                        scheduled_time = datetime.strptime(time_str, fmt)
                        break
                    except ValueError:
                        continue

            post = Post(
                id=int(row.get("id", idx)),
                content=content,
                platforms=platforms,
                scheduled_time=scheduled_time,
                image_path=row.get("image_path", "").strip() or None,
                image_url=row.get("image_url", "").strip() or None,
                hashtags=row.get("hashtags", "").strip() or None,
                status=row.get("status", "pending").strip().lower(),
                link=row.get("link", "").strip() or None,
                title=row.get("title", "").strip() or None,
            )
            return post

        except Exception as e:
            logger.error(f"Row {idx}: Failed to parse - {e}")
            return None

    def read_all(self) -> List[Post]:
        """Read all posts from the Google Sheet."""
        try:
            records = self.worksheet.get_all_records()
            posts = []

            for idx, row in enumerate(records, start=1):
                post = self._row_to_post(row, idx)
                if post:
                    posts.append(post)

            logger.info(f"Loaded {len(posts)} posts from Google Sheet.")
            return posts

        except Exception as e:
            logger.error(f"Failed to read Google Sheet: {e}")
            return []

    def read_pending(self) -> List[Post]:
        """Read only pending/due posts."""
        posts = self.read_all()
        now = datetime.now()

        pending = []
        for post in posts:
            if post.status in ("pending", "scheduled"):
                if post.scheduled_time is None or post.scheduled_time <= now:
                    pending.append(post)

        logger.info(f"Found {len(pending)} pending/due posts from Google Sheet.")
        return pending

    def mark_posted(self, posts: List[Post]):
        """Update the sheet to mark posts as 'posted'."""
        try:
            # Find the status column index
            headers = self.worksheet.row_values(1)
            if "status" not in headers:
                logger.warning("No 'status' column found in sheet. Cannot mark as posted.")
                return

            status_col = headers.index("status") + 1  # gspread uses 1-indexed

            # Batch update cells
            cells_to_update = []
            for post in posts:
                # Row = post.id + 1 (header row offset)
                row_num = post.id + 1
                cells_to_update.append(
                    gspread.Cell(row=row_num, col=status_col, value="posted")
                )

            if cells_to_update:
                self.worksheet.update_cells(cells_to_update)
                logger.info(f"Marked {len(cells_to_update)} posts as 'posted' in Google Sheet.")

        except Exception as e:
            logger.error(f"Failed to update sheet status: {e}")

    def add_post(self, post: Post):
        """Append a new post row to the sheet."""
        try:
            row = [
                post.id,
                post.content,
                ",".join(post.platforms),
                post.scheduled_time.isoformat() if post.scheduled_time else "",
                post.image_path or "",
                post.hashtags or "",
                post.status,
                post.link or "",
            ]
            self.worksheet.append_row(row)
            logger.info(f"Added new post to Google Sheet: ID {post.id}")

        except Exception as e:
            logger.error(f"Failed to add post to sheet: {e}")
