from logging import getLogger

from apscheduler.schedulers.asyncio import AsyncIOScheduler

logger = getLogger(__name__)

scheduler = AsyncIOScheduler()


async def collect_metrics_job() -> None:
    """Scheduled job to collect quality metrics from all configured sources."""
    logger.info("Running scheduled metrics collection (placeholder)")


def start_scheduler() -> None:
    """Start the APScheduler with the collect job."""
    scheduler.add_job(collect_metrics_job, "interval", hours=1, id="collect_metrics")
    scheduler.start()
    logger.info("Collect scheduler started")


def shutdown_scheduler() -> None:
    """Shutdown the scheduler gracefully."""
    scheduler.shutdown(wait=False)
    logger.info("Collect scheduler stopped")
