"""Scheduled runs start late on GitHub: a late one must still send, once a day."""
from argparse import Namespace
from datetime import datetime
from zoneinfo import ZoneInfo

import pytest

import main
from store import State

CFG = {"settings": {"timezone": "Europe/Lisbon", "target_hour": 5}}
RUN = Namespace(dry_run=False)


def at(hour, day=27):
    return datetime(2026, 12, day, hour, 30, tzinfo=ZoneInfo("Europe/Lisbon"))


@pytest.fixture
def state(tmp_path, monkeypatch):
    monkeypatch.setenv("GITHUB_EVENT_NAME", "schedule")
    return State(tmp_path / "state.json")


def test_hours_late_run_still_goes_ahead(state):
    assert main.guard(CFG, RUN, state, at(5)) == ""
    assert main.guard(CFG, RUN, state, at(13)) == ""


def test_run_before_target_hour_waits_for_a_later_one(state):
    assert "Before 05:00" in main.guard(CFG, RUN, state, at(1))


def test_only_one_digest_a_day(state):
    state.data["last_sent_date"] = "2026-12-27"
    state.save()
    reloaded = State(state.path)
    assert "already sent" in main.guard(CFG, RUN, reloaded, at(13))
    assert main.guard(CFG, RUN, reloaded, at(5, day=28)) == ""


def test_manual_run_ignores_the_guard(state, monkeypatch):
    monkeypatch.setenv("GITHUB_EVENT_NAME", "workflow_dispatch")
    state.data["last_sent_date"] = "2026-12-27"
    assert main.guard(CFG, RUN, state, at(1)) == ""
