"""Read and publish the project-owned theme state."""

import json
from pathlib import Path
from tempfile import NamedTemporaryFile

STATE_FILE = Path(".agents/state.json")
INDEX_FILE = "project-theme-indexing.md"


def read_state(project: Path) -> dict:
    try:
        data = json.loads((project / STATE_FILE).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def write_atomic(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        pending = Path(stream.name)
        try:
            stream.write(data)
            stream.close()
            pending.replace(path)
        finally:
            pending.unlink(missing_ok=True)


def read_theme(project: Path) -> dict[str, str] | None:
    state = read_state(project)
    theme = state.get("theme")
    if state.get("configured") is not True or not isinstance(theme, dict):
        return None
    if not all(isinstance(theme.get(key), str) for key in ("id", "name", "directory")):
        return None
    path_keys = ("directory", "stylesheet", "shell", "settings", "index")
    reference = {key: theme[key] for key in ("id", "name")}
    for key in path_keys:
        value = theme.get(key)
        if not isinstance(value, str):
            return None
        path = (project / value).resolve()
        if not path.is_relative_to(project.resolve()):
            return None
        reference[key] = str(path)
    if not all(Path(reference[key]).is_file() for key in path_keys if key != "directory"):
        return None
    return reference
