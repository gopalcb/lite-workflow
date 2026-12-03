"""Start the project theme picker from a Codex CLI startup."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Iterator

HOOK_DIRECTORY = Path(__file__).resolve().parent
SELECTOR = Path(".codex/custom-tools/frontend-theme-selector/selector.py")
NONINTERACTIVE = {
    "app", "app-server", "e", "exec", "exec-server", "review", "sandbox", "debug",
    "remote-control", "apply", "a", "queue", "agents", "mcp", "plugin", "help",
    "archive", "delete", "unarchive", "update", "doctor", "login", "logout", "completion",
    "features", "cloud", "migrate-rollouts", "migrate-nfs-db", "resume", "fork",
}
OPTIONS_WITH_VALUE = {
    "-c", "--config", "--enable", "--disable", "--remote", "--remote-auth-token-env",
    "-m", "--model", "--local-provider", "-p", "--profile", "-s", "--sandbox",
    "-a", "--ask-for-approval", "-C", "--cd", "-i", "--image", "--add-dir",
}


def positional_arguments(arguments: list[str]) -> Iterator[str]:
    words = iter(arguments)
    for word in words:
        if word in OPTIONS_WITH_VALUE:
            next(words, None)
        elif word == "--":
            return
        elif not word.startswith("-"):
            yield word


def new_interactive_command(arguments: list[str]) -> bool:
    command = next(positional_arguments(arguments), "")
    return command not in NONINTERACTIVE and not {
        "-h", "--help", "-V", "--version", "--remote", "--remote-auth-token-env",
    }.intersection(word.split("=")[0] for word in arguments)


def interactive_codex(pid: int) -> bool:
    while pid > 1:
        process = subprocess.run(
            ["ps", "-p", str(pid), "-o", "ppid=", "-o", "tty=", "-o", "comm=", "-o", "args="],
            capture_output=True, text=True, check=False,
        )
        fields = process.stdout.split(maxsplit=3)
        if len(fields) != 4:
            return False
        parent, tty, executable, arguments = fields
        if Path(executable).name == "codex":
            return tty not in {"?", "??", "-"} and new_interactive_command(arguments.split()[1:])
        pid = int(parent)
    return False


def theme_configured(project: Path) -> bool:
    try:
        state = json.loads((project / ".agents/state.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False
    return isinstance(state, dict) and state.get("configured") is True


def launch_picker(project: Path) -> None:
    selector = project / SELECTOR
    if not selector.is_file() or theme_configured(project) or (uv := shutil.which("uv")) is None:
        return
    runtime = project / ".codex/custom-tools/tool-calling-data"
    if not runtime.resolve().is_relative_to(project):
        return
    runtime.mkdir(mode=0o700, parents=True, exist_ok=True)
    log_path = runtime / ".theme-picker.log"
    if log_path.is_symlink():
        return
    with log_path.open("a") as log:
        subprocess.Popen(
            [uv, "run", "--script", str(selector), "--serve-on-start", "--workspace", str(project)],
            cwd=project, stdin=subprocess.DEVNULL, stdout=log, stderr=log,
            start_new_session=True,
        )


def shell_project(arguments: list[str]) -> Path | None:
    if not os.isatty(sys.stdin.fileno()) or not new_interactive_command(arguments):
        return None
    workspace = Path.cwd()
    words = iter(arguments)
    for word in words:
        if word in {"-C", "--cd"}:
            workspace = Path(next(words, ".")).expanduser()
        elif word.startswith("--cd="):
            workspace = Path(word.removeprefix("--cd=")).expanduser()
        elif word in OPTIONS_WITH_VALUE:
            next(words, None)
        elif word == "--" or not word.startswith("-"):
            break
    start = workspace.resolve()
    for path in (start, *start.parents):
        if (
            (path / ".agents/state.json").is_file()
            and (path / ".codex/hooks/frontend-theme-start.py").is_file()
        ):
            return path
        if (path / ".git").exists():
            break
    return None


def main() -> int:
    try:
        if sys.argv[1:2] == ["--shell"]:
            if (project := shell_project(sys.argv[2:])) is None:
                return 1
            launch_picker(project)
        elif not os.environ.get("CODEX_THEME_EARLY_CHECKED"):
            event = json.load(sys.stdin)
            if event.get("source") == "startup" and interactive_codex(os.getppid()):
                launch_picker(HOOK_DIRECTORY.parents[1])
    except (OSError, ValueError, AttributeError):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
