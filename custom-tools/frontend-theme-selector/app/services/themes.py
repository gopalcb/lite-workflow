"""Read saved theme instances and locate reusable builder assets."""

import json
import re
from dataclasses import dataclass
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from types import ModuleType

ThemeSettings = dict[str, str | int | bool]

PICKER_SETTINGS: ThemeSettings = {
    "font": "ibm-plex-mono", "palette": "blue", "mode": "dark", "background": "slate",
    "header-height": 50, "header-gap": 20, "nav-gap": 5, "header-sticky": True,
    "nav-sticky": True, "nav-labels": False, "size": "mid-small", "control-height": 0,
    "control-width": 0, "radius": 3, "nav-width": 200, "body-width": 100,
    "menu-bar-gap": 4, "input-focus-border": False,
}


@dataclass(frozen=True)
class Theme:
    id: str
    name: str
    description: str
    settings: ThemeSettings


class ThemeLibrary:
    def __init__(self, root: Path, instances: Path | None = None) -> None:
        self.root = root.resolve()
        self.instances = instances if instances is not None else self.root / "theme-instance-data"
        self.builder = self.load_builder()
        self.components = tuple(
            (slug, label) for _, _, entries in self.builder.GROUPS for slug, label in entries
        )
        self.picker_assets = (
            "theme-shell.css", "app-shell/shell.css", "fonts/fonts.css",
            "components/button/button.css", "components/simple-card/simple-card.css",
        )

    def load_builder(self) -> ModuleType:
        source = self.root / "flask-indexing-app/app.py"
        spec = spec_from_file_location("reusable_theme_builder", source)
        if not source.is_file() or spec is None or spec.loader is None:
            raise ValueError(f"Reusable theme builder not found at {self.root}.")
        builder = module_from_spec(spec)
        spec.loader.exec_module(builder)
        return builder

    def discover(self) -> dict[str, Theme]:
        themes = {}
        for path in sorted(self.instances.glob("*.json"), reverse=True):
            if path.is_symlink() or not re.fullmatch(r"[A-Za-z0-9_-]{1,120}", path.stem):
                continue
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue
            if not isinstance(data, dict):
                continue
            name = next(
                (value.strip() for key in ("title", "name")
                 if isinstance(value := data.get(key), str) and value.strip()),
                "",
            )
            if not name:
                continue
            description = data.get("description")
            themes[path.stem] = Theme(
                id=path.stem, name=name[:80],
                description=description.strip()[:500] if isinstance(description, str) else "",
                settings=self.builder.settings_with_defaults(data),
            )
        return themes

    def asset(self, name: str) -> Path | None:
        path = self.builder.ASSET_FILES.get(name)
        if name == "catalogue.css":
            path = self.root / "flask-indexing-app/static/catalogue.css"
        if path is None:
            return None
        resolved = path.resolve()
        if resolved.is_relative_to(self.root) and resolved.is_file():
            return resolved
        return None

    def variables(self, settings: ThemeSettings) -> dict[str, str]:
        variables = {}
        for key in self.builder.NUMBER_FIELDS:
            value = settings[key]
            if key in {"control-height", "control-width"} and value == 0:
                continue
            variables[f"--setting-{key}"] = f"{value}{'%' if key == 'body-width' else 'px'}"
        return variables
