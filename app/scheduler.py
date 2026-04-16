"""
APScheduler-based scheduler for automated post scheduling.
Monitors CSV / Google Sheets for due posts and publishes them.
"""

import os
from datetime import datetime
from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.triggers.interval import IntervalTrigger
from apscheduler.triggers.date import DateTrigger
from apscheduler.events import EVENT_JOB_ERROR, EVENT_JOB_EXECUTED

from app.config import Settings
from app.poster import PostManager
from app.sources.csv_reader import CSVSourceReader
from app.sources.google_sheets import GoogleSheetsReader
from app.utils.logger import setup_logger

logger = setup_logger(__name__)


class PostScheduler:
    """
    Background scheduler that checks for due posts and publishes them.
    Supports both interval-based polling and exact-time scheduling.
    """

    def __init__(self, settings: Settings):
        self.settings = settings
        self.manager = PostManager(settings)
        self.scheduler = BlockingScheduler(
            timezone=settings.scheduler.timezone
        )
        self._setup_listeners()

    def _setup_listeners(self):
        """Register event listeners for job success/failure."""

        def job_executed(event):
            logger.info(f"Scheduled job completed: {event.job_id}")

        def job_error(event):
            logger.error(
                f"Scheduled job failed: {event.job_id} — {event.exception}"
            )

        self.scheduler.add_listener(job_executed, EVENT_JOB_EXECUTED)
        self.scheduler.add_listener(job_error, EVENT_JOB_ERROR)

    def _check_and_post(self):
        """
        Polling job: Check CSV/Google Sheet for pending posts and publish.
        This runs on a configurable interval.
        """
        logger.info("⏰ Checking for due posts...")

        sources = []

        # Check for CSV files in data directory
        data_dir = self.settings.data_dir
        for fname in os.listdir(data_dir):
            if fname.endswith(".csv"):
                csv_path = os.path.join(data_dir, fname)
                try:
                    sources.append(("csv", CSVSourceReader(csv_path)))
                except FileNotFoundError:
                    continue

        # Check Google Sheets if configured
        if self.settings.google_sheets.is_configured:
            try:
                sources.append(("gsheet", GoogleSheetsReader(self.settings)))
            except Exception as e:
                logger.error(f"Failed to connect to Google Sheets: {e}")

        if not sources:
            logger.info("No data sources found. Place CSV files in data/ or configure Google Sheets.")
            return

        total_posted = 0

        for source_type, reader in sources:
            pending = reader.read_pending()

            if not pending:
                logger.info(f"No pending posts from {source_type} source.")
                continue

            logger.info(f"Found {len(pending)} pending post(s) from {source_type}.")

            for post in pending:
                results = self.manager.publish(post)

                any_success = any(r["success"] for r in results.values())
                if any_success:
                    total_posted += 1

                for platform, result in results.items():
                    status = "✅" if result["success"] else "❌"
                    logger.info(
                        f"  {status} {platform}: {result['message']}"
                    )

            # Mark successful posts
            reader.mark_posted(pending)

        logger.info(f"📊 Posting cycle complete. {total_posted} post(s) published.")

    def schedule_post(self, post, run_date: datetime):
        """Schedule a specific post for a specific time."""
        job_id = f"post_{post.id}_{run_date.strftime('%Y%m%d%H%M%S')}"

        self.scheduler.add_job(
            func=self.manager.publish,
            trigger=DateTrigger(run_date=run_date),
            args=[post],
            id=job_id,
            name=f"Post #{post.id} at {run_date}",
            replace_existing=True,
        )

        logger.info(f"Post #{post.id} scheduled for {run_date}")

    def start(self):
        """Start the scheduler with interval-based polling."""
        interval = self.settings.scheduler.check_interval_minutes

        logger.info(
            f"🚀 Starting scheduler. Polling every {interval} minute(s). "
            f"Timezone: {self.settings.scheduler.timezone}"
        )

        # Add the recurring check job
        self.scheduler.add_job(
            func=self._check_and_post,
            trigger=IntervalTrigger(minutes=interval),
            id="poll_sources",
            name="Check sources for due posts",
            replace_existing=True,
            next_run_time=datetime.now(),  # Run immediately on start
        )

        try:
            self.scheduler.start()
        except (KeyboardInterrupt, SystemExit):
            logger.info("Scheduler shutting down.")
            self.stop()

    def stop(self):
        """Gracefully stop the scheduler."""
        if self.scheduler.running:
            self.scheduler.shutdown(wait=False)
            logger.info("Scheduler stopped.")

    def get_jobs(self) -> list:
        """Get all scheduled jobs."""
        jobs = self.scheduler.get_jobs()
        return [
            {
                "id": job.id,
                "name": job.name,
                "next_run": str(job.next_run_time),
                "trigger": str(job.trigger),
            }
            for job in jobs
        ]
