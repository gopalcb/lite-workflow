# /// script
# requires-python = ">=3.13,<3.15"
# dependencies = ["Flask>=3.1,<4", "mcp>=1,<2", "selenium>=4,<5"]
# ///

"""Open the theme picker and deliver its selection to the active Codex task."""

import argparse
import json
import os
import sys
from pathlib import Path
from threading import Lock, Thread, Timer
from typing import TypedDict

from mcp.server.fastmcp import FastMCP
from selenium import webdriver
from selenium.common.exceptions import WebDriverException
from werkzeug.serving import BaseWSGIServer, make_server

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app import create_app
from app.services.selection import Selection, SelectionSession
from app.services.themes import Theme, discover_themes, read_default
from tool_call_log import DATA, record, start


HOST = "127.0.0.1"
PORT = 2026
SESSION_SECONDS = 15 * 60
THEME_ROOT = Path(os.environ.get(
    "FRONTEND_THEME_LIBRARY", "~/workspace/codex-plugins/ui-theme-libs"
)).expanduser()
WORKSPACE = Path(__file__).resolve().parents[3]
DEFAULT_PATH = WORKSPACE / ".frontend-theme-default.json"

mcp = FastMCP("frontend-theme-selector")


class OpenResult(TypedDict):
    url: str
    selection_id: str
    tool_call_id: str
    browser_opened: bool


class PendingPicker:
    def __init__(self, default_path: Path = DEFAULT_PATH) -> None:
        themes = discover_themes(THEME_ROOT)
        call_id = start("frontend_theme_selector", action="open_selector")
        if not themes:
            record("frontend_theme_selector", call_id, status="failed")
            raise ValueError(f"No usable theme catalogues found in {THEME_ROOT}.")

        self.session = SelectionSession(call_id=call_id)
        self.browser: webdriver.Chrome | None = None
        try:
            self.server = self.bind(themes, default_path)
        except RuntimeError:
            record("frontend_theme_selector", call_id, status="failed")
            raise
        self.thread = Thread(target=self.server.serve_forever, daemon=True)
        self.timer = Timer(SESSION_SECONDS, self.close)
        self.timer.daemon = True
        self.close_lock = Lock()
        self.closed = False
        self.thread.start()
        self.timer.start()

    def bind(self, themes: dict[str, Theme], default_path: Path) -> BaseWSGIServer:
        app = create_app(themes, self.session, default_path, DATA / "theme-selections.sqlite3")
        try:
            return make_server(HOST, PORT, app, threaded=True)
        except (OSError, SystemExit) as error:
            raise RuntimeError(f"Cannot start the theme selector on {HOST}:{PORT}.") from error

    @property
    def url(self) -> str:
        return f"http://{HOST}:{PORT}/pick/{self.session.token}/"

    def open_browser(self) -> None:
        try:
            self.browser = webdriver.Chrome()
            self.browser.set_page_load_timeout(30)
            self.browser.get(self.url)
        except (OSError, WebDriverException) as error:
            self.close(status="failed")
            raise RuntimeError("Selenium could not launch Google Chrome.") from error

    def close(self, status: str = "expired") -> None:
        with self.close_lock:
            if self.closed:
                return
            self.timer.cancel()
            with self.session.lock:
                if self.session.result is None:
                    record("frontend_theme_selector", self.session.call_id, status=status)
                self.session.ready.set()
            self.server.shutdown()
            self.server.server_close()
            self.closed = True
            if self.browser is not None:
                try:
                    self.browser.quit()
                except (OSError, WebDriverException):
                    pass


_picker: PendingPicker | None = None
_picker_lock = Lock()


@mcp.tool()
def get_default_theme() -> dict[str, str] | None:
    """Read the workspace's saved theme for UI work without opening the picker."""
    call_id = start("frontend_theme_selector", action="get_default_theme")
    theme = read_default(DEFAULT_PATH, discover_themes(THEME_ROOT))
    result = theme.reference() if theme else None
    record("frontend_theme_selector", call_id, status="read", output=result)
    return result


@mcp.tool()
def open_selector() -> OpenResult:
    """Open only for the first UI build or when the user explicitly asks to open it.

    Show the returned URL to the user and call wait_for_selection with the returned
    selection_id. Use the submitted theme and instructions in the current UI task.
    """
    global _picker
    with _picker_lock:
        if _picker is None or _picker.closed:
            _picker = PendingPicker()
            _picker.open_browser()
        picker = _picker

    return {
        "url": picker.url, "selection_id": picker.session.token,
        "browser_opened": True, "tool_call_id": picker.session.call_id,
    }


@mcp.tool()
def wait_for_selection(selection_id: str) -> dict[str, str | Selection]:
    """Wait up to 30 seconds for Save and close. While pending, call again until submitted
    or expired. On submission, continue the current request with the returned selection.
    """
    with _picker_lock:
        picker = _picker
    if picker is None or selection_id != picker.session.token:
        return {"status": "expired"}
    if not picker.session.ready.wait(timeout=30):
        return {"status": "pending"}
    if picker.session.result is None:
        return {"status": "expired"}
    result = picker.session.result
    picker.close()
    return {
        "status": "submitted", "selection": result,
        "tool_call_id": picker.session.call_id,
        "selection_record_id": picker.session.finalized_id or "",
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--serve", action="store_true", help="Print a picker URL and wait for submission."
    )
    if not parser.parse_args().serve:
        mcp.run()
        return

    picker = PendingPicker()
    picker.open_browser()
    print(picker.url, flush=True)
    try:
        picker.session.ready.wait()
        if picker.session.result is not None:
            print(json.dumps(picker.session.result, indent=2))
    except KeyboardInterrupt:
        print("Theme selection cancelled.", file=sys.stderr)
    finally:
        picker.close()


if __name__ == "__main__":
    main()
