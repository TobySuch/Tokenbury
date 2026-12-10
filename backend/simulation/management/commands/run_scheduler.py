"""Run the town ticker and the werewolf runner side by side.

Each enabled mode gets its own thread and polling interval, so a long werewolf
day never delays a town tick. The commands themselves decide whether anything
is actually due.
"""

import logging
import signal
import threading
from dataclasses import dataclass

from django.conf import settings
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError
from django.db import close_old_connections

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class Job:
    name: str
    command: tuple[str, ...]
    interval_seconds: float


def enabled_jobs() -> list[Job]:
    jobs = []
    if settings.TOWN_TICKER_ENABLED:
        jobs.append(
            Job(
                "town",
                ("run_ticker", "--catchup"),
                settings.TICKER_POLL_INTERVAL_MINUTES * 60,
            )
        )
    if settings.WEREWOLF_TICKER_ENABLED:
        jobs.append(
            Job(
                "werewolf",
                ("run_day", "--if-due"),
                settings.WEREWOLF_POLL_INTERVAL_MINUTES * 60,
            )
        )
    return jobs


def run_job(job: Job, stop: threading.Event) -> None:
    while not stop.is_set():
        # Django connections are per thread and may have gone stale while asleep.
        close_old_connections()
        try:
            call_command(*job.command)
        except Exception:
            logger.exception("%s run failed", job.name)
        finally:
            close_old_connections()
        stop.wait(job.interval_seconds)


def run_jobs(jobs: list[Job], stop: threading.Event) -> None:
    """Run each job in its own thread until stop is set."""
    # Daemon threads: a run still in progress doesn't hold up shutdown.
    for job in jobs:
        threading.Thread(
            target=run_job, args=(job, stop), name=job.name, daemon=True
        ).start()
    stop.wait()


class Command(BaseCommand):
    help = "Run the enabled tickers (town, werewolf) on their own schedules."

    def handle(self, *args, **options):
        jobs = enabled_jobs()
        if not jobs:
            raise CommandError(
                "Nothing to run: set TOWN_TICKER_ENABLED or WEREWOLF_TICKER_ENABLED."
            )
        stop = threading.Event()
        for signum in (signal.SIGTERM, signal.SIGINT):
            signal.signal(signum, lambda *_: stop.set())
        for job in jobs:
            logger.info(
                "%s: checking every %g minutes", job.name, job.interval_seconds / 60
            )
        run_jobs(jobs, stop)
