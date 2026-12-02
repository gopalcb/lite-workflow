"""Bridge typed browser actions to the workspace's private Playwright MCP child."""

import json
import shutil
import tempfile
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import timedelta
from pathlib import Path
from typing import Any

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from mcp.types import TextContent
from schema import ROOT, BrowserConfig, Viewport

RUN_CODE = "browser_run_code_unsafe"
PROGRAM = (ROOT / "browser.js").read_text(encoding="utf-8")


class PlaywrightBrowser:
    def __init__(self, session: ClientSession, timeout: int) -> None:
        self.session = session
        self.timeout = timeout
        self.dialog_policy: dict[str, Any] = {"accept": False}

    async def call(
        self, step: dict[str, Any], *, retry_dialog: bool = True
    ) -> dict[str, Any]:
        if step["action"] == "dialog":
            name = step.get("name")
            if name not in {"accept", "dismiss"}:
                return {
                    "ok": False,
                    "error": "Use accept or dismiss for a browser dialog.",
                }
            self.dialog_policy = {"accept": name == "accept"}
            if name == "accept" and "value" in step:
                self.dialog_policy["promptText"] = step["value"]
            return {"ok": True, "data": {"next_dialog": name}}

        payload = json.dumps({**step, "timeout": self.timeout}, ensure_ascii=True)
        code = (
            "async (page) => {\n"
            + PROGRAM
            + "\nreturn await runBrowserStep(page, "
            + payload
            + ");\n}"
        )
        result = await self.session.call_tool(RUN_CODE, {"code": code})
        text = next(
            (item.text for item in result.content if isinstance(item, TextContent)), ""
        )
        modal = text.partition("\n### Modal state\n")[2].partition("\n### ")[0]
        if "can be handled by browser_handle_dialog" in modal:
            policy = self.dialog_policy
            self.dialog_policy = {"accept": False}
            handled = await self.session.call_tool("browser_handle_dialog", policy)
            if handled.isError:
                return {
                    "ok": False,
                    "error": "Playwright could not close the browser dialog.",
                }
            if result.isError or step["action"] in {
                "animation",
                "assert",
                "diagnostics",
                "inspect",
                "mutations",
                "screenshot",
                "snapshot",
                "tabs",
            }:
                if retry_dialog:
                    return await self.call(step, retry_dialog=False)
                return {
                    "ok": False,
                    "error": "A second browser dialog interrupted the action.",
                }
            return {
                "ok": True,
                "data": {"dialog": "accepted" if policy["accept"] else "dismissed"},
            }
        for content in result.content:
            if not isinstance(content, TextContent):
                continue
            text = content.text.partition("### Result\n")[2] or content.text
            for line in text.splitlines():
                if not line.startswith('{"ok":'):
                    continue
                data = json.loads(line)
                if isinstance(data, dict) and isinstance(data.get("ok"), bool):
                    if data["ok"] and step["action"] == "tab_select":
                        selected = await self.session.call_tool(
                            "browser_tabs",
                            {"action": "select", "index": step["index"]},
                        )
                        if selected.isError:
                            return {
                                "ok": False,
                                "error": "Playwright could not select the tab.",
                            }
                    return data
        if result.isError:
            message = next(
                (item.text for item in result.content if isinstance(item, TextContent)),
                "",
            )
            if (
                "expected executable" in message
                or "Executable doesn't exist" in message
            ):
                raise RuntimeError(
                    "Install Chromium with Playwright before running the tool."
                )
            raise RuntimeError("Playwright MCP could not run the browser probe.")
        raise RuntimeError("Playwright MCP returned no browser probe result.")


def browser_parameters(
    path: Path, settings: BrowserConfig, viewport: Viewport, origins: list[str]
) -> StdioServerParameters:
    cli = ROOT / "node_modules" / "@playwright" / "mcp" / "cli.js"
    if not cli.is_file():
        raise RuntimeError(
            "Run npm ci in playwright-ui-tool to install Playwright MCP."
        )
    node = shutil.which("node")
    workspace_node = (
        ROOT.parents[2] / "local-lang-model-chat" / ".tools" / "bin" / "node"
    )
    if node is None and workspace_node.is_file():
        node = str(workspace_node)
    if node is None:
        raise RuntimeError(
            "Install Node.js 20 or newer and make node available on PATH."
        )
    args = [
        str(cli),
        "--browser",
        "chromium",
        "--isolated",
        "--sandbox",
        "--ignore-roots",
        "--no-webmcp",
        "--snapshot-mode",
        "none",
        "--image-responses",
        "omit",
        "--codegen",
        "none",
        "--console-level",
        "error",
        "--block-service-workers",
        "--allowed-origins",
        ";".join(origins),
        "--output-dir",
        str(path),
        "--viewport-size",
        f"{viewport.width}x{viewport.height}",
        "--timeout-action",
        str(settings.action_timeout_ms),
        "--timeout-navigation",
        str(settings.action_timeout_ms),
        "--timeout-settle",
        "0",
    ]
    if settings.headless:
        args.append("--headless")
    return StdioServerParameters(command=node, args=args, cwd=path)


@asynccontextmanager
async def launch_browser(
    settings: BrowserConfig, viewport: Viewport, origins: list[str]
) -> AsyncIterator[PlaywrightBrowser]:
    with tempfile.TemporaryDirectory(prefix="playwright-ui-mcp-") as scratch:
        parameters = browser_parameters(Path(scratch), settings, viewport, origins)
        error: Exception | None = None
        async with (
            stdio_client(parameters) as (reader, writer),
            ClientSession(
                reader, writer, read_timeout_seconds=timedelta(seconds=40)
            ) as session,
        ):
            try:
                await session.initialize()
                yield PlaywrightBrowser(session, settings.action_timeout_ms)
            except Exception as exc:  # noqa: BLE001 - preserve failures across MCP task groups
                error = exc
        if error is not None:
            raise error
