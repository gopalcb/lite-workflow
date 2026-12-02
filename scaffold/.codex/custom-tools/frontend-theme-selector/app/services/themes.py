"""Discover local theme bundles and store the workspace's default theme."""

import json
import os
import tempfile
from dataclasses import dataclass
from pathlib import Path
from re import fullmatch


@dataclass(frozen=True)
class Theme:
    id: str
    name: str
    version: str
    description: str
    directory: Path

    def asset(self, name: str) -> Path | None:
        relative = Path(name)
        if relative.is_absolute() or ".." in relative.parts:
            return None
        path = (self.directory / relative).resolve()
        if path.is_relative_to(self.directory) and path.is_file():
            return path
        return None

    def reference(self) -> dict[str, str]:
        reference = {
            "id": self.id,
            "name": self.name,
            "version": self.version,
            "directory": str(self.directory),
        }
        for key, filename in (
            ("guide", "GUIDE.md"),
            ("manifest", "manifest.json"),
            ("tokens", "tokens.json"),
            ("stylesheet", "theme.css"),
            ("catalogue", "index.html"),
            ("catalogue_markup", "catalogue-body.html"),
            ("catalogue_stylesheet", "catalogue.css"),
            ("components", "components/README.md"),
        ):
            if path := self.asset(filename):
                reference[key] = str(path)
        return reference


def discover_themes(root: Path) -> dict[str, Theme]:
    if not root.is_dir():
        return {}

    themes = {}
    root = root.resolve()
    for directory in sorted(root.iterdir()):
        if not directory.is_dir() or directory.is_symlink():
            continue

        manifest = (directory / "manifest.json").resolve()
        catalogue = (directory / "index.html").resolve()
        if not (
            manifest.is_relative_to(directory)
            and catalogue.is_relative_to(directory)
            and catalogue.is_file()
        ):
            continue

        try:
            data = json.loads(manifest.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if not isinstance(data, dict):
            continue

        theme_id = data.get("id")
        name = data.get("name")
        if not isinstance(theme_id, str) or not fullmatch(r"[a-z0-9][a-z0-9_-]*", theme_id):
            continue
        if not isinstance(name, str) or not name.strip():
            continue

        themes.setdefault(
            theme_id,
            Theme(
                id=theme_id,
                name=name,
                version=str(data.get("version", "")),
                description=str(data.get("description", "")),
                directory=directory,
            ),
        )
    return themes


def read_default(path: Path, themes: dict[str, Theme]) -> Theme | None:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(data, dict) or not isinstance(data.get("theme_id"), str):
        return None
    return themes.get(data["theme_id"])


def write_default(path: Path, theme: Theme) -> None:
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", dir=path.parent, delete=False
    ) as temporary:
        pending = Path(temporary.name)
        try:
            json.dump({"theme_id": theme.id}, temporary)
            temporary.write("\n")
            temporary.close()
            os.replace(pending, path)
        finally:
            pending.unlink(missing_ok=True)
