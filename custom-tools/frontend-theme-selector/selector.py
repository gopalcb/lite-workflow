# /// script
# requires-python = ">=3.13,<3.15"
# dependencies = ["Flask>=3.1,<4", "httpx>=0.28,<0.29", "mcp>=1,<2", "pyyaml>=6,<7", "selenium>=4,<5"]
# ///

"""Launch or reuse the workspace's Selenium picker and return the indexed theme."""

import argparse
import fcntl
import json
import os
import re
import subprocess
import sys
from contextlib import suppress
from pathlib import Path
from threading import Thread
from time import monotonic, sleep
from typing import TypedDict

import httpx
from mcp.server.fastmcp import FastMCP
from selenium import webdriver
from selenium.common.exceptions import WebDriverException
from werkzeug.serving import make_server

TOOLS_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOLS_ROOT))

from app import create_app
from app.services.project_state import read_state, read_theme, write_atomic
from app.services.selection import SelectionSession, SelectionStatus
from app.services.themes import ThemeLibrary
import tool_call_log
from tool_call_log import record, start


HOST = "127.0.0.1"
WORKSPACE = TOOLS_ROOT.parent
if WORKSPACE.name == ".codex":
    WORKSPACE = WORKSPACE.parent
RUNTIME_PATH = Path(".codex/custom-tools/tool-calling-data")
RUNTIME = WORKSPACE / RUNTIME_PATH
RENDEZVOUS = RUNTIME / ".theme-picker.json"
SESSION_SECONDS = 15 * 60
COMPLETE_SECONDS = 5 * 60
CUSTOM_THEME_LIBRARY = os.environ.get("FRONTEND_THEME_LIBRARY")
THEME_ROOT = Path(CUSTOM_THEME_LIBRARY).expanduser() if CUSTOM_THEME_LIBRARY else TOOLS_ROOT / "static-theme-builder"

mcp = FastMCP("frontend-theme-selector")


class OpenResult(TypedDict):
    url: str
    selection_id: str
    tool_call_id: str
    browser_opened: bool


def picker_status(url: str) -> SelectionStatus | None:
    try:
        with httpx.Client(trust_env=False, timeout=1) as client:
            response = client.get(f"{url}status")
            response.raise_for_status()
            return response.json()
    except (httpx.HTTPError, ValueError):
        return None


def read_picker() -> OpenResult | None:
    try:
        info = json.loads(RENDEZVOUS.read_text(encoding="utf-8"))
        port, token = info["port"], info["selection_id"]
        if type(port) is not int or not 1 <= port <= 65535:
            return None
        if not isinstance(token, str) or not re.fullmatch(r"[A-Za-z0-9_-]{32}", token):
            return None
        url = f"http://{HOST}:{port}/pick/{token}/"
        return {
            "url": url, "selection_id": token, "tool_call_id": info["tool_call_id"],
            "browser_opened": True,
        }
    except (OSError, ValueError, KeyError, TypeError):
        pass
    return None


def load_theme_library() -> ThemeLibrary:
    if not CUSTOM_THEME_LIBRARY:
        # The zsh launcher runs checkout code before Codex trusts the project.
        # Read project presets as data and keep using the bundled builder code.
        instances = WORKSPACE / ".codex/custom-tools/static-theme-builder/theme-instance-data"
        if instances.resolve().is_relative_to(WORKSPACE) and instances.is_dir():
            return ThemeLibrary(THEME_ROOT, instances=instances)
    return ThemeLibrary(THEME_ROOT)


def serve_picker(only_unconfigured: bool = False) -> None:
    RUNTIME.mkdir(mode=0o700, parents=True, exist_ok=True)
    with (RUNTIME / ".theme-picker.lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return
        if only_unconfigured and read_state(WORKSPACE).get("configured") is True:
            return
        RENDEZVOUS.unlink(missing_ok=True)
        session = SelectionSession(call_id=start("frontend_theme_selector", action="open_selector"))
        browser = None
        server = None
        status = "failed"
        try:
            library = load_theme_library()
            app = create_app(library, session, WORKSPACE, tool_call_log.DATA / "theme-selections.sqlite3")
            server = make_server(HOST, 0, app, threaded=True)
            Thread(target=server.serve_forever, daemon=True).start()
            browser = webdriver.Chrome()
            browser.set_page_load_timeout(30)
            url = f"http://{HOST}:{server.server_port}/pick/{session.token}/"
            browser.get(url)
            write_atomic(RENDEZVOUS, json.dumps({
                "port": server.server_port, "selection_id": session.token,
                "tool_call_id": session.call_id,
            }).encode("utf-8"))
            print(url, flush=True)
            while True:
                with session.lock:
                    status = session.status
                    if session.closing:
                        break
                    idle = monotonic() - session.updated_at
                lifetime = COMPLETE_SECONDS if status == "submitted" else SESSION_SECONDS
                if status != "indexing":
                    if idle >= lifetime or not browser.window_handles:
                        break
                sleep(1)
        except (OSError, WebDriverException, ValueError) as error:
            print(str(error), file=sys.stderr, flush=True)
        finally:
            if status != "submitted":
                record(
                    "frontend_theme_selector", session.call_id,
                    status="failed" if status == "failed" else "expired",
                )
            if server is not None:
                server.shutdown()
                server.server_close()
            if browser is not None:
                with suppress(OSError, WebDriverException):
                    browser.quit()
            RENDEZVOUS.unlink(missing_ok=True)


@mcp.tool()
def get_default_theme() -> dict[str, str] | None:
    """Return the configured project theme files and component index for UI work."""
    return read_theme(WORKSPACE)


@mcp.tool()
def open_selector() -> OpenResult:
    """Open or reuse the Selenium picker. Share its URL and wait for selection and indexing."""
    current = read_picker()
    if current is not None and (state := picker_status(current["url"])):
        if state["status"] != "submitted":
            return current
        with httpx.Client(trust_env=False, timeout=5) as client:
            client.post(f"{current['url']}retire").raise_for_status()
        for _ in range(25):
            if read_picker() != current:
                break
            sleep(.2)

    RUNTIME.mkdir(mode=0o700, parents=True, exist_ok=True)
    with (RUNTIME / ".theme-picker.log").open("a") as log:
        subprocess.Popen(
            [sys.executable, str(Path(__file__).resolve()), "--serve"],
            cwd=WORKSPACE, stdin=subprocess.DEVNULL, stdout=log, stderr=log,
            start_new_session=True,
        )
    for _ in range(150):
        if (active := read_picker()) and active != current and picker_status(active["url"]):
            return active
        sleep(.2)
    raise RuntimeError("The theme selector could not start. See .theme-picker.log in tool-calling-data.")


@mcp.tool()
def wait_for_selection(selection_id: str) -> SelectionStatus:
    """Wait for Save and indexing to finish. Retry after an indexing error from the browser tab."""
    deadline = monotonic() + 25
    state = None
    while monotonic() < deadline:
        current = read_picker()
        if current is None or current["selection_id"] != selection_id:
            return {"status": "expired"}
        state = picker_status(current["url"])
        if state is None:
            return {"status": "expired"}
        if state["status"] in {"failed", "submitted"}:
            return state
        sleep(1)
    return state or {"status": "pending"}


def main() -> None:
    global WORKSPACE, RUNTIME, RENDEZVOUS

    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--serve", action="store_true", help="Host the picker in a Selenium window.")
    mode.add_argument("--serve-on-start", action="store_true", help="Host only if unconfigured.")
    parser.add_argument("--workspace", type=Path, help="Project root for a startup picker.")
    args = parser.parse_args()
    if args.workspace:
        if not args.serve_on_start:
            parser.error("--workspace requires --serve-on-start")
        WORKSPACE = args.workspace.resolve()
        RUNTIME = WORKSPACE / RUNTIME_PATH
        RENDEZVOUS = RUNTIME / ".theme-picker.json"
        if not os.environ.get("CODEX_TOOL_CALLING_DATA"):
            tool_call_log.DATA = RUNTIME
    if args.serve or args.serve_on_start:
        serve_picker(only_unconfigured=args.serve_on_start)
    else:
        mcp.run()


if __name__ == "__main__":
    main()
