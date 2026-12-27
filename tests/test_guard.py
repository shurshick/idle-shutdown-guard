from datetime import datetime, timedelta
from unittest.mock import Mock

import pytest

from test_schedule import guard, at


@pytest.fixture
def monitor(monkeypatch, tmp_path):
    class Clock:
        now = Mock(return_value=at(20))

    monkeypatch.setattr(guard, "datetime", Clock)
    monkeypatch.setattr(guard, "SYSTEM_CONFIG", tmp_path / "system.ini")
    monkeypatch.setattr(guard, "USER_CONFIG", tmp_path / "user.ini")
    monkeypatch.setattr(guard, "active_session", Mock(return_value=True))
    monkeypatch.setattr(guard, "idle_seconds", Mock(return_value=3900))
    monkeypatch.setattr(guard, "ask_defer", Mock(return_value="timeout"))
    monkeypatch.setattr(guard.subprocess, "run", Mock())
    return guard.Config(), guard.GuardState()


def test_hours(monitor):
    cfg, state = monitor
    for start in range(24):
        cfg.begin_hour = start
        for hour in range(7, 17):
            guard.datetime.now.return_value = at(hour)
            guard.check_once(cfg, state)
            guard.status_text(cfg, state)
    guard.idle_seconds.assert_not_called()
    guard.active_session.assert_not_called()
    guard.ask_defer.assert_not_called()
    assert guard.should_watch_now(guard.Config(begin_hour=12), at(2))


def test_pause_during_countdown(monitor):
    guard.datetime.now.return_value = at(7) - timedelta(minutes=2)
    def finish(cfg):
        guard.datetime.now.return_value = at(7)
        return "timeout"
    guard.ask_defer.side_effect = finish
    guard.check_once(*monitor)
    guard.ask_defer.assert_called_once()
    guard.subprocess.run.assert_not_called()


@pytest.mark.parametrize("idle", [None, 0, 3599])
def test_no_warning(monitor, idle):
    guard.idle_seconds.return_value = idle
    guard.check_once(*monitor)
    guard.ask_defer.assert_not_called()


@pytest.mark.parametrize("idle,expected", [(None, 0), (12, 0), (3900, 1)])
def test_final_check(monitor, idle, expected):
    guard.idle_seconds.side_effect = [3600, idle]
    guard.check_once(*monitor)
    assert guard.subprocess.run.call_count == expected


def test_defer(monitor):
    guard.ask_defer.return_value = "defer"
    guard.check_once(*monitor)
    guard.datetime.now.return_value = at(21) - timedelta(seconds=1)
    guard.check_once(*monitor)
    guard.idle_seconds.assert_called_once()
    guard.datetime.now.return_value = at(21)
    guard.idle_seconds.return_value = 120
    guard.check_once(*monitor)
    guard.ask_defer.assert_called_once()
    guard.idle_seconds.return_value = 3600
    guard.check_once(*monitor)
    assert guard.ask_defer.call_count == 2
    guard.subprocess.run.assert_not_called()


def test_changed_config(monitor):
    guard.save_user_config(guard.Config(begin_hour=23))
    guard.check_once(*monitor)
    guard.subprocess.run.assert_not_called()


def test_session_inactive(monitor):
    guard.active_session.side_effect = [True, False]
    guard.check_once(*monitor)
    guard.subprocess.run.assert_not_called()


def test_explicit_shutdown(monitor):
    guard.ask_defer.return_value = "shutdown"
    guard.check_once(*monitor)
    guard.subprocess.run.assert_called_once_with(
        ["systemctl", "poweroff", "--ignore-inhibitors"], check=True, timeout=30)


def test_save(monitor):
    cfg, _ = monitor
    cfg.shutdown_command = 'notify-send "100%"'
    guard.save_user_config(cfg)
    assert guard.load_config() == cfg
    with pytest.raises(ValueError):
        guard.save_user_config(guard.Config(shutdown_command='"'))
    assert guard.load_config() == cfg
    guard.USER_CONFIG.write_text("[settings]\nidle_minutes=0")
    with pytest.raises(ValueError):
        guard.load_config()


def test_wayland(monkeypatch):
    monkeypatch.setenv("WAYLAND_DISPLAY", "wayland-0")
    monkeypatch.setenv("DISPLAY", ":0")
    monkeypatch.setattr(guard.shutil, "which", lambda name: name)
    assert guard.idle_from_xprintidle() is None
