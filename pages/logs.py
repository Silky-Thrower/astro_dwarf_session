"""Log viewer - a "log window" for keeping an eye on what's happening
during a long/unattended run (useful especially in native mode, where
there's no visible terminal to watch).

There is ONE shared log file for the whole process (dwarf_python_api's
my_logger.py - log_file is a module-level global, not per-device), but
every line is already tagged with a "[dwarf_uid]" prefix via
register_thread_device_label()/the "%(device)s" format field - so a
single tail view, with a text filter, covers all devices without
needing a real per-device file split (a separate, still-PENDING
feature - see my_logger.py's own exclude_thread_from_shared_log(),
whose per-device FileHandler counterpart was never actually wired up).

Reads the TAIL of the file efficiently (seek from the end, not load the
whole file) - a long overnight test can produce a genuinely large log,
and this page polls every few seconds for the duration of a session."""
from __future__ import annotations

import os

from nicegui import ui

import dwarf_python_api.lib.my_logger as my_logger

from components.i18n import t
from components.network_info import get_lan_port, get_local_ip
from components.pwa import add_pwa_head_tags
from components.theme import apply_theme
from components.observatory_shell import observatory_header

_POLL_INTERVAL_S = 3.0
_TAIL_BYTES = 200_000  # ~last few thousand lines, generous but bounded
_MAX_DISPLAYED_LINES = 1000


def _read_tail(path: str, max_bytes: int) -> list[str]:
    try:
        size = os.path.getsize(path)
    except OSError:
        return []
    with open(path, "rb") as f:
        if size > max_bytes:
            f.seek(size - max_bytes)
            f.readline()  # discard the first (likely partial) line
        else:
            f.seek(0)
        data = f.read()
    text = data.decode("utf-8", errors="replace")
    return text.splitlines()


def build_logs_page() -> None:
    @ui.page("/logs", title="Astro Dwarf Session - Logs")
    def logs_page() -> None:
        add_pwa_head_tags()
        apply_theme()
        observatory_header("logs")
        with ui.column().classes("w-full obs-logs-workspace gap-3"):
            with ui.row().classes("items-center justify-between w-full obs-logs-toolbar"):
                ui.button(icon="arrow_back", on_click=lambda: ui.navigate.to("/")).props(
                    "flat round"
                ).classes("obs-logs-back")
                ui.label(t("logs_title")).classes("obs-logs-title")
                ui.button(icon="refresh", on_click=lambda: _refresh()).props(
                    "flat round dense"
                ).classes("obs-logs-refresh")

            # LAN access readout (user-requested Sep 2026): not tied to
            # any one Dwarf, so it lives here rather than the per-device
            # settings page. LAN_PORT is published once at startup
            # (astro_dwarf_ui.py) via app.storage.general - server-wide,
            # so this doesn't need PORT threaded through this page.
            ip = get_local_ip()
            port = get_lan_port()
            ui.label(f"\U0001f4e1 LAN access: http://{ip}:{port}").classes(
                "obs-logs-lan"
            )

            log_path = my_logger.log_file
            if not log_path:
                ui.label(t("logs_disabled")).classes("text-grey-6")
                return
            ui.label(t("logs_path", path=os.path.abspath(log_path))).classes(
                "obs-logs-path"
            )

            with ui.row().classes("items-center gap-3 w-full obs-logs-filterbar"):
                filter_input = ui.input(t("logs_filter_placeholder")).classes("flex-1 obs-logs-filter").props("outlined dense clearable")
                autoscroll_cb = ui.checkbox(t("logs_autoscroll"), value=True).classes("obs-logs-autoscroll")

            # Only the viewer is paused; logging to disk continues normally.
            # A frozen snapshot also avoids text selection disappearing on refresh.
            shown_lines: list[str] = []
            with ui.row().classes("w-full items-center gap-2 flex-wrap"):
                pause_cb = ui.checkbox(t("logs_pause_refresh"), value=False)

                async def copy_visible_logs() -> None:
                    if not shown_lines:
                        ui.notify(t("logs_empty"), type="warning")
                        return
                    try:
                        await ui.clipboard.write("\n".join(shown_lines))
                    except Exception as exc:
                        ui.notify(t("logs_copy_error", error=str(exc)), type="negative")
                        return
                    ui.notify(t("logs_copied", count=len(shown_lines)), type="positive")

                ui.button(t("logs_copy_visible"), icon="content_copy", on_click=copy_visible_logs).props(
                    "outline no-caps"
                )

            log_area = ui.column().classes(
                "w-full gap-0 obs-logs-console overflow-auto"
            )

            def _line_color(line: str) -> str:
                if " ERROR " in line or " - ERROR" in line:
                    return "obs-log-error"
                if " WARNING " in line:
                    return "obs-log-warning"
                if " SUCCESS " in line:
                    return "obs-log-success"
                return "obs-log-default"

            def _refresh() -> None:
                lines = _read_tail(log_path, _TAIL_BYTES)
                needle = filter_input.value.strip().lower()
                if needle:
                    lines = [line for line in lines if needle in line.lower()]
                lines = lines[-_MAX_DISPLAYED_LINES:]
                shown_lines[:] = lines

                log_area.clear()
                with log_area:
                    if not lines:
                        ui.label(t("logs_empty")).classes("obs-logs-empty")
                    for line in lines:
                        ui.label(line).classes(f"obs-logs-line whitespace-pre-wrap {_line_color(line)}")

                if autoscroll_cb.value:
                    ui.run_javascript(
                        f"getElement({log_area.id}).scrollTop = "
                        f"getElement({log_area.id}).scrollHeight"
                    )

            # Manual refresh/filtering is always available, even while paused.
            filter_input.on_value_change(lambda _: _refresh())
            ui.timer(_POLL_INTERVAL_S, lambda: None if pause_cb.value else _refresh())
            _refresh()
