"""
Scheduler service using APScheduler.
Handles scheduled batch execution with auto-resume on app restart.
Supports multiple run times per day via comma-separated times or presets.
"""
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.events import EVENT_JOB_ERROR, EVENT_JOB_EXECUTED
import logging

from src.services.retention import run_retention_cleanup

logger = logging.getLogger(__name__)

# Global scheduler instance
scheduler = BackgroundScheduler()


def _on_job_executed(event):
    """Callback when a job completes."""
    logger.info(f"Scheduled job '{event.job_id}' executed successfully")


def _on_job_error(event):
    """Callback when a job fails."""
    logger.error(f"Scheduled job '{event.job_id}' failed: {event.exception}")


def start_scheduler():
    """Start the scheduler and load all scheduled batches."""
    if scheduler.running:
        logger.info("Scheduler already running")
        return
    
    # Add event listeners
    scheduler.add_listener(_on_job_executed, EVENT_JOB_EXECUTED)
    scheduler.add_listener(_on_job_error, EVENT_JOB_ERROR)
    
    # Load scheduled batches from config
    reload_schedules()

    # Daily retention cleanup
    scheduler.add_job(
        run_retention_cleanup,
        CronTrigger(hour=3, minute=0),
        kwargs={"trigger_mode": "scheduled"},
        id="retention_cleanup",
        name="Retention Cleanup",
        replace_existing=True,
    )
    
    # Start scheduler
    scheduler.start()
    logger.info("Scheduler started")


def stop_scheduler():
    """Stop the scheduler gracefully."""
    if scheduler.running:
        scheduler.shutdown(wait=True)
        logger.info("Scheduler stopped")


def reload_schedules():
    """Reload all batch schedules from config."""
    from src.config.batches import get_scheduled_batches
    
    # Remove existing batch jobs
    for job in scheduler.get_jobs():
        if job.id.startswith("batch_"):
            scheduler.remove_job(job.id)
    
    # Add scheduled batches
    batches = get_scheduled_batches()
    
    for batch in batches:
        schedule_batch(batch.name, batch.schedule_times)
    
    logger.info(f"Reloaded {len(batches)} scheduled batches")


from typing import List


def schedule_batch(batch_name: str, times: List[str]) -> bool:
    """
    Schedule a batch to run at specified time(s) daily.
    Creates one cron trigger per time for accurate scheduling.
    
    Args:
        batch_name: Name of the batch
        times: List of times like ["08:30", "14:45", "18:00"]
    
    Returns:
        True if scheduled successfully
    """
    if not times:
        logger.warning(f"No times provided for batch '{batch_name}'")
        return False
    
    try:
        # First remove any existing jobs for this batch
        unschedule_batch(batch_name)
        
        # Create one trigger per time for accurate minute precision
        for i, time_str in enumerate(times):
            if ":" not in time_str:
                continue
                
            hour, minute = time_str.split(":")
            job_id = f"batch_{batch_name}_{i}"
            
            trigger = CronTrigger(hour=int(hour), minute=int(minute))
            
            scheduler.add_job(
                _run_scheduled_batch,
                trigger,
                args=[batch_name],
                id=job_id,
                name=f"Batch: {batch_name} @ {time_str}",
                replace_existing=True,
            )
        
        logger.info(f"Scheduled batch '{batch_name}' at {len(times)} time(s): {times}")
        return True
        
    except Exception as e:
        logger.error(f"Failed to schedule batch '{batch_name}': {e}")
        return False


def unschedule_batch(batch_name: str):
    """Remove all scheduled jobs for a batch."""
    prefix = f"batch_{batch_name}"
    removed = 0
    
    for job in scheduler.get_jobs():
        if job.id.startswith(prefix):
            scheduler.remove_job(job.id)
            removed += 1
    
    if removed:
        logger.info(f"Unscheduled {removed} job(s) for batch '{batch_name}'")
    
    return removed > 0


def _run_scheduled_batch(batch_name: str):
    """Called by scheduler to run a batch."""
    from src.services.batch_runner import run_batch
    
    logger.info(f"Running scheduled batch: {batch_name}")
    
    # Get SAP session if available
    session = None
    try:
        import win32com.client
        from src.core.sap_utils import get_first_session

        session = get_first_session(win32com.client)
    except Exception:
        logger.warning("No SAP session available for scheduled batch")
    
    # Run the batch
    result = run_batch(batch_name, session=session, trigger_mode="scheduled")
    
    if result.status == "failed":
        raise Exception(f"Batch failed: {result.error or 'Unknown error'}")
    
    return result


def get_next_run_time(batch_name: str) -> str:
    """Get the next scheduled run time for a batch."""
    prefix = f"batch_{batch_name}_"
    next_times = [
        job.next_run_time
        for job in scheduler.get_jobs()
        if job.id.startswith(prefix) and job.next_run_time
    ]
    if next_times:
        return min(next_times).strftime("%Y-%m-%d %H:%M")
    return "Not scheduled"
