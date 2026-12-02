"""Exercise the registered MCP tool against a disposable local test application."""

import argparse
import asyncio
import json
import threading
import tomllib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

WORKSPACE = Path(__file__).resolve().parents[4]
PAGE = b"""<!doctype html>
<html lang="en"><meta charset="utf-8"><title>UI fixture</title>
<style>
  #save { border-radius: 4px; background: rgb(15, 30, 45); transition: transform 100ms; }
  #save:hover { background: rgb(25, 50, 75); transform: translateX(4px); }
  #pulse { animation: pulse 120ms ease-in-out; }
  @keyframes pulse { from { opacity: 0; } to { opacity: 1; } }
  @media (prefers-reduced-motion: reduce) { #pulse { animation: none; } }
</style>
<body>
  <label for="display">Display name</label>
  <input id="display" />
  <label><input type="checkbox" id="subscribe" /> Subscribe</label>
  <label for="color">Color</label>
  <select id="color"><option value="blue">Blue</option><option value="green">Green</option></select>
  <button id="save">Save settings</button>
  <button id="explore">Show details</button><p id="details" hidden>Details ready</p>
  <button id="confirm">Confirm choice</button>
  <section id="output" aria-live="polite"></section>
  <a href="/secondary" target="_blank">Open secondary tab</a>
  <script>
    const save = document.querySelector('#save');
    save.addEventListener('click', () => {
      document.querySelector('#output').innerHTML = '<strong id="pulse">Saved</strong>';
      console.debug('fixture.settings.saved');
      fetch('/api/settings?token=network-only-secret', { method: 'POST', body: 'body-only-secret' });
      fetch('/api/unavailable');
      fetch('http://127.0.0.1:1/blocked-fixture').catch(() => {});
      setTimeout(() => { throw new Error('fixture crash'); }, 0);
    });
    document.querySelector('#confirm').onclick = () => {
      document.querySelector('#confirm').textContent = confirm('Continue?') ? 'Accepted' : 'Dismissed';
    };
    document.querySelector('#explore').onclick = () => document.querySelector('#details').hidden = false;
  </script>
</body></html>"""


class Fixture(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        path = self.path.split("?")[0]
        if path == "/api/unavailable":
            self.respond(500, b"fixture service unavailable", "text/plain")
        else:
            self.respond(200, PAGE, "text/html; charset=utf-8")

    def do_POST(self) -> None:
        self.rfile.read(int(self.headers.get("Content-Length", "0")))
        self.respond(200, b"{}", "application/json")

    def respond(self, status: int, body: bytes, content_type: str) -> None:
        self.send_response(status)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Content-Type", content_type)
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, _format: str, *_args: Any) -> None:
        pass


def step(action: str, css: str | None = None, **args: Any) -> dict[str, Any]:
    return {"action": action, **({"target": {"css": css}} if css else {}), **args}


def verify(kind: str, css: str | None = None, **args: Any) -> dict[str, Any]:
    return step("assert", css, kind=kind, **args)


def scripted(url: str) -> dict[str, Any]:
    return {
        "url": url + "?token=navigation-only-secret",
        "goal": "Summarize the scripted UI test, styling and diagnostics. All required steps are supplied.",
        "mode": "debugging",
        "context": "The fixture intentionally emits one uncaught JavaScript exception, HTTP 500,"
        " and a blocked request. The page should remain usable.",
        "criteria": [
            {
                "id": "saved",
                "expected": "Saved feedback appears on clicking Save settings.",
            },
            {
                "id": "style",
                "expected": "Save radius is 4px and the hover color is rgb(25, 50, 75).",
            },
            {"id": "logs", "expected": "Save emits debug log fixture.settings.saved."},
            {
                "id": "network",
                "expected": "POST /api/settings returns 200 and /api/unavailable returns 500.",
            },
            {
                "id": "animation",
                "expected": "The pulse animation ends after clicking Save.",
            },
            {
                "id": "dom",
                "expected": "Saving adds the #pulse element and updates #output.",
            },
        ],
        "reproduction_steps": [
            "Fill the form, hover over Save settings, then click it."
        ],
        "steps": [
            step("fill", "#display", value="Synthetic user"),
            step("focus", "#display"),
            verify("focused", "#display"),
            step("press", "#display", value="End"),
            step("type", "#display", value="!"),
            verify("value", "#display", value="Synthetic user!"),
            step("check", "#subscribe"),
            verify("checked", "#subscribe"),
            step("select", "#color", name="Green"),
            verify("value", "#color", value="green"),
            step("inspect", "#save", properties=["border-radius", "background-color"]),
            verify("css", "#save", name="border-radius", value="4px", check_id="style"),
            step("hover", "#save"),
            verify(
                "css",
                "#save",
                name="background-color",
                value="rgb(25, 50, 75)",
                check_id="style",
            ),
            verify("animation_event", value="transform", name="transitionend"),
            step("click", "#save"),
            verify("text", "#pulse", value="Saved", check_id="saved"),
            verify(
                "animation_event",
                value="pulse",
                name="animationend",
                check_id="animation",
            ),
            verify("mutation", value="#output", name="childList", check_id="dom"),
            verify(
                "console", name="debug", value="fixture.settings.saved", check_id="logs"
            ),
            verify(
                "request",
                name="POST",
                value="/api/settings",
                status=200,
                check_id="network",
            ),
            verify("request", value="/api/unavailable", status=500, check_id="network"),
            verify("request_failed", value="/blocked-fixture"),
            verify("page_error", value="fixture crash"),
            step("dialog", name="accept"),
            step("click", "#confirm"),
            verify("text", "#confirm", value="Accepted"),
            step("viewport", viewport={"width": 390, "height": 844}),
            step("motion", value="reduce"),
            step("inspect", "#pulse", properties=["animation-name"]),
            verify("css", "#pulse", name="animation-name", value="none"),
            step("screenshot", "#output"),
            step(
                "click",
                target={"role": "link", "name": "Open secondary tab"},
                opens_tab=True,
            ),
            step("tabs"),
            step("tab_select", index=1),
            verify("url", value="/secondary"),
            step("tab_close", index=1),
        ],
    }


def exploratory(url: str) -> dict[str, Any]:
    return {
        "url": url,
        "goal": "Click Show details and verify that the resulting status text is visible.",
        "reproduction_steps": [
            "Click Show details. Details ready should become visible."
        ],
        "criteria": [{"id": "details", "expected": "Details ready becomes visible."}],
    }


async def run(case: str, url: str) -> None:
    path = WORKSPACE / ".codex" / "config.toml"
    params = tomllib.loads(path.read_text())["mcp_servers"]["playwright_ui_tool"]
    arguments = StdioServerParameters(
        command=params["command"], args=params["args"], cwd=WORKSPACE
    )
    async with (
        stdio_client(arguments) as (reader, writer),
        ClientSession(reader, writer) as client,
    ):
        await client.initialize()
        tools = await client.list_tools()
        assert [tool.name for tool in tools.tools] == ["run_ui_check"]
        context = exploratory(url) if case == "explore" else scripted(url)
        result = await client.call_tool("run_ui_check", {"request": context})
        assert not result.isError, result.content
        data = result.structuredContent
        assert data, result.content
        print(
            f"{case}: {data['status']} / {data['verdict']} — {data['report_path']}",
            flush=True,
        )
        assert data["evidence_path"], data["report"]
        evidence_text = Path(data["evidence_path"]).read_text()
        entries = [json.loads(line) for line in evidence_text.splitlines()]
        if case == "offline":
            assert data["status"] == "partial" and data["verdict"] == "passed", data[
                "report"
            ]
            assert "Local model endpoint" in data["report"], data["report"]
            return
        assert data["status"] == "completed", data["report"]
        assert data["verdict"] == "passed", data["report"]
        assert all(check["status"] == "passed" for check in data["checks"]), data[
            "report"
        ]
        assert data["screenshots"], data["report"]
        assert all(
            Path(file).read_bytes().startswith(b"\x89PNG\r\n\x1a\n")
            for file in data["screenshots"]
        )
        if case == "scripted":
            assert not [entry for entry in entries if not entry["result"]["ok"]], data[
                "report"
            ]
            inspected = next(
                item
                for item in entries
                if item["action"] == "inspect"
                and item["result"]["data"]["id"] == "pulse"
            )
            assert inspected["result"]["data"]["reduced_motion"] is True
            assert inspected["result"]["data"]["viewport"]["width"] == 390
            assert all(
                secret not in evidence_text and secret not in data["report"]
                for secret in (
                    "navigation-only-secret",
                    "network-only-secret",
                    "body-only-secret",
                )
            )
        else:
            assert any(
                entry["source"] == "model" and entry["action"] == "click"
                for entry in entries
            )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("case", choices=["scripted", "explore", "offline"])
    args = parser.parse_args()
    with ThreadingHTTPServer(("127.0.0.1", 0), Fixture) as server:
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            asyncio.run(run(args.case, f"http://127.0.0.1:{server.server_port}/"))
        finally:
            server.shutdown()
            thread.join()
