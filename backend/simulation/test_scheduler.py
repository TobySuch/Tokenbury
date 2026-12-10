import threading

import pytest

from simulation.management.commands import run_scheduler
from simulation.management.commands.run_scheduler import Job, enabled_jobs, run_jobs

MODULE = "simulation.management.commands.run_scheduler"


@pytest.fixture(autouse=True)
def no_database(monkeypatch):
    monkeypatch.setattr(f"{MODULE}.close_old_connections", lambda: None)


@pytest.mark.parametrize(
    ("town", "werewolf", "expected"),
    [
        (False, False, []),
        (True, False, ["town"]),
        (False, True, ["werewolf"]),
        (True, True, ["town", "werewolf"]),
    ],
)
def test_flags_pick_the_jobs(settings, town, werewolf, expected):
    settings.TOWN_TICKER_ENABLED = town
    settings.WEREWOLF_TICKER_ENABLED = werewolf
    assert [job.name for job in enabled_jobs()] == expected


def test_each_job_has_its_own_command_and_interval(settings):
    settings.TOWN_TICKER_ENABLED = True
    settings.WEREWOLF_TICKER_ENABLED = True
    settings.TICKER_POLL_INTERVAL_MINUTES = 5
    settings.WEREWOLF_POLL_INTERVAL_MINUTES = 15

    town, werewolf = enabled_jobs()

    assert town.command == ("run_ticker", "--catchup")
    assert town.interval_seconds == 300
    assert werewolf.command == ("run_day", "--if-due")
    assert werewolf.interval_seconds == 900


def run_until_stopped(jobs, stop):
    runner = threading.Thread(target=run_jobs, args=(jobs, stop), daemon=True)
    runner.start()
    assert stop.wait(5), "jobs did not reach the expected state"
    runner.join(5)
    assert not runner.is_alive()


def test_a_long_run_does_not_block_the_other_job(monkeypatch):
    stop = threading.Event()
    release = threading.Event()
    town_runs = []

    def fake_call_command(name, *args):
        if name == "slow":
            release.wait(5)
            return
        town_runs.append(name)
        if len(town_runs) == 3:
            release.set()
            stop.set()

    monkeypatch.setattr(f"{MODULE}.call_command", fake_call_command)

    run_until_stopped(
        [Job("slow", ("slow",), 0.01), Job("fast", ("fast",), 0.01)], stop
    )

    assert len(town_runs) >= 3


def test_a_failing_run_is_logged_and_retried(monkeypatch, caplog):
    stop = threading.Event()
    runs = []

    def fake_call_command(name, *args):
        runs.append(name)
        if len(runs) == 1:
            raise RuntimeError("boom")
        stop.set()

    monkeypatch.setattr(f"{MODULE}.call_command", fake_call_command)

    run_until_stopped([Job("town", ("run_ticker",), 0.01)], stop)

    assert len(runs) == 2
    assert "town run failed" in caplog.text


def test_command_refuses_to_start_with_nothing_enabled(settings):
    settings.TOWN_TICKER_ENABLED = False
    settings.WEREWOLF_TICKER_ENABLED = False
    with pytest.raises(run_scheduler.CommandError):
        run_scheduler.Command().handle()
