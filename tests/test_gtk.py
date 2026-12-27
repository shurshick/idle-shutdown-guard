import os

import pytest

from test_schedule import guard


def test_windows(tmp_path, monkeypatch):
    if not guard.load_gtk():
        pytest.skip("GTK display unavailable")
    from gi.repository import Gdk, Gtk, GLib

    monkeypatch.setattr(guard, "USER_CONFIG", tmp_path / "config.ini")
    monkeypatch.setattr(guard, "SYSTEM_CONFIG", tmp_path / "defaults.ini")
    monkeypatch.setattr(guard, "should_watch_now", lambda *_: True)
    cfg = guard.Config()
    seen = []

    def capture(name, response):
        dialog = next(w for w in Gtk.Window.list_toplevels()
                      if isinstance(w, Gtk.Dialog) and w.get_visible())
        try:
            if os.environ.get("GUARD_SCREENSHOTS"):
                window = dialog.get_window()
                image = Gdk.pixbuf_get_from_window(window, 0, 0, window.get_width(),
                                                   window.get_height())
                image.savev(os.path.join(os.environ["GUARD_SCREENSHOTS"], name + ".png"),
                            "png", [], [])
            seen.append(name)
        finally:
            dialog.response(response)
        return False

    GLib.timeout_add(350, capture, "settings", Gtk.ResponseType.OK)
    assert guard.show_settings_dialog(cfg) == cfg
    assert guard.load_config() == cfg
    GLib.timeout_add(350, capture, "warning", Gtk.ResponseType.DELETE_EVENT)
    assert guard.ask_defer(cfg) == "defer"
    assert guard.ask_defer(guard.Config(warning_timeout_minutes=0.01)) == "timeout"
    GLib.timeout_add(350, capture, "status", Gtk.ResponseType.CLOSE)
    assert not guard.show_status_dialog(cfg, guard.GuardState(idle=1200))
    assert seen == ["settings", "warning", "status"]
