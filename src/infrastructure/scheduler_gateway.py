"""APScheduler adapter for daily batch scheduling."""

from collections.abc import Callable

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger


class BackgroundSchedulerGateway:
    """Scheduler adapter with simple prefix-based job management."""

    def __init__(self) -> None:
        self._scheduler = BackgroundScheduler()

    def start(self) -> None:
        if not self._scheduler.running:
            self._scheduler.start()

    def schedule_daily(
        self,
        job_id: str,
        hour: int,
        minute: int,
        callback: Callable[[], None],
    ) -> None:
        self._scheduler.add_job(
            callback,
            CronTrigger(hour=hour, minute=minute),
            id=job_id,
            replace_existing=True,
        )

    def unschedule_prefix(self, prefix: str) -> None:
        for job in self._scheduler.get_jobs():
            if job.id.startswith(prefix):
                self._scheduler.remove_job(job.id)

    def next_run_for_prefix(self, prefix: str) -> str:
        next_times = [
            job.next_run_time
            for job in self._scheduler.get_jobs()
            if job.id.startswith(prefix) and job.next_run_time
        ]
        if not next_times:
            return "Not scheduled"
        return min(next_times).strftime("%Y-%m-%d %H:%M")
