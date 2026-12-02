# /// script
# requires-python = "==3.13.*"
# dependencies = ["mcp>=1,<2"]
# ///

"""Serve a Tk clarification form over MCP stdio."""

import asyncio
import json
import sys
from contextlib import suppress
from pathlib import Path

from mcp.server.fastmcp import FastMCP
from tool_call_log import record, start

mcp = FastMCP("user_form")
FORM_TIMEOUT_MS = 10 * 60 * 1000


@mcp.tool()
async def ask_user(questions: list[str]) -> dict[str, str]:
    """Open a popup form for up to ten minutes and return the submitted answers."""
    call_id = start("ask_user_form", questions=questions)
    try:
        answers = await collect_answers(questions)
    except asyncio.CancelledError:
        record("ask_user_form", call_id, status="cancelled")
        raise
    except Exception as error:
        record("ask_user_form", call_id, status="failed", error=type(error).__name__)
        raise
    record(
        "ask_user_form", call_id, status="submitted" if answers else "closed", output=answers
    )
    return answers


async def collect_answers(questions: list[str]) -> dict[str, str]:
    if not questions:
        return {}
    # Tk runs on the child process's main thread and exits with the window.
    process = await asyncio.create_subprocess_exec(
        sys.executable,
        str(Path(__file__).resolve()),
        "--show-form",
        stdin=asyncio.subprocess.PIPE,
        stdout=asyncio.subprocess.PIPE,
    )
    try:
        output, _ = await process.communicate(json.dumps(questions).encode("utf-8"))
    except asyncio.CancelledError:
        with suppress(ProcessLookupError):
            process.terminate()
        raise
    if process.returncode:
        raise RuntimeError("Could not complete the clarification form.")
    return json.loads(output)


def show_form(questions: list[str]) -> dict[str, str]:
    """Run the window and collect its answers on the native GUI thread."""
    import tkinter as tk

    answers: dict[str, str] = {}
    root = tk.Tk()
    try:
        root.title("Agent: Clarification Needed")
        root.attributes("-topmost", True)
        tk.Label(
            root,
            text=(
                "ⓘ INFO\n"
                "Codex opened this form by calling a tool in the workspace's custom "
                "workflow. The workspace owner builds and operates the form and the "
                "workflow that calls it, independently of OpenAI Codex's built-in tools."
            ),
            anchor="w",
            background="#e8f2ff",
            foreground="#183b62",
            justify="left",
            padx=12,
            pady=8,
            wraplength=400,
        ).pack(fill="x", padx=12, pady=(12, 4))

        entries: list[tuple[str, tk.Entry]] = []
        for question in questions:
            tk.Label(root, text=question, anchor="w", justify="left", wraplength=400).pack(
                fill="x", padx=12, pady=(10, 2)
            )
            entry = tk.Entry(root, width=55)
            entry.pack(fill="x", padx=12, pady=(0, 6))
            entries.append((question, entry))

        if entries:
            entries[0][1].focus()

        def submit() -> None:
            answers.update((question, entry.get().strip()) for question, entry in entries)
            root.quit()

        tk.Button(root, text="Submit", command=submit).pack(pady=12)
        root.bind("<Return>", lambda _: submit())
        root.protocol("WM_DELETE_WINDOW", root.quit)
        root.after(FORM_TIMEOUT_MS, root.quit)
        root.mainloop()
        return answers
    finally:
        root.destroy()


def main() -> None:
    if sys.argv[1:] == ["--show-form"]:
        print(json.dumps(show_form(json.load(sys.stdin))))
    else:
        mcp.run()


if __name__ == "__main__":
    main()
