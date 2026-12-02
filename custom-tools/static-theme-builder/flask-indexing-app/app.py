import json
import re
from datetime import datetime, timezone
from pathlib import Path
from tempfile import NamedTemporaryFile
from uuid import uuid4

from flask import Flask, abort, jsonify, render_template, request, send_from_directory, url_for
from jinja2 import ChoiceLoader, FileSystemLoader, PrefixLoader


THEME_ROOT = Path(__file__).resolve().parent.parent
COMPONENTS_ROOT = THEME_ROOT / "components"
FONTS = {"sans": "Sans", "ibm-plex-mono": "IBM Plex Mono"}
MODES = {"dark": "Dark", "light": "Light"}
BACKGROUNDS = {"graphite": "Graphite", "slate": "Slate", "stone": "Stone"}
PALETTES = {
    "blue": "Cyan & Lilac",
    "iris": "Lilac & Rose",
    "jade": "Mint & Gold",
    "ember": "Amber & Blue",
    "rose": "Coral & Teal",
}
APPEARANCE = {"font": FONTS, "mode": MODES, "background": BACKGROUNDS, "palette": PALETTES}
SIZES = {
    "small": "Small", "mid-small": "Mid-small", "medium": "Medium",
    "mid-large": "Mid-large", "large": "Large",
}
CHOICES = {**APPEARANCE, "size": SIZES}
INSTANCE_TEXT_LIMITS = {"name": 80, "description": 500}
NUMBER_FIELDS = {
    "header-height": ("Header height", 48, 160, 57),
    "header-gap": ("Header menu gap", 0, 64, 24),
    "nav-gap": ("Left menu gap", 0, 40, 2),
    "nav-width": ("Left panel width", 120, 480, 176),
    "body-width": ("Page content width", 35, 100, 100),
    "menu-bar-gap": ("Menu underline gap", 0, 24, 4),
    "control-height": ("Control height", 0, 112, 0),
    "control-width": ("Control width", 0, 900, 0),
    "radius": ("Border radius", 0, 48, 0),
}
TOGGLES = {
    "header-sticky": ("Sticky header", False),
    "nav-sticky": ("Sticky left panel", False),
    "nav-labels": ("Show menu group labels", True),
    "input-focus-border": ("Show extra border on focused inputs", True),
}
DEFAULTS = {
    **{field: next(iter(options)) for field, options in CHOICES.items()},
    "size": "medium",
    **{field: spec[3] for field, spec in NUMBER_FIELDS.items()},
    **{field: spec[1] for field, spec in TOGGLES.items()},
}

GROUPS = (
    ("controls", "Controls", (
        ("textbox", "Textbox"),
        ("dropdown", "Dropdown"),
        ("textarea", "Textarea"),
        ("checkbox", "Checkbox"),
        ("radiobutton", "Radio button"),
        ("button", "Button"),
    )),
    ("composition", "Composition", (
        ("simple-card", "Simple card"),
        ("card-with-head", "Card with header"),
        ("form-group", "Form group"),
        ("card-variants", "Card variants"),
        ("article", "Articles"),
        ("header", "Headers"),
        ("footer", "Footers"),
    )),
    ("feedback", "Data & feedback", (
        ("table", "Tables"),
        ("spinner", "Loaders"),
        ("feedback", "Feedback"),
        ("popup", "Dialogs"),
        ("toast", "Toasts"),
    )),
)
COMPONENTS = [slug for _, _, entries in GROUPS for slug, _ in entries]
COMPONENT_CSS = [f"components/{slug}/{slug}.css" for slug in COMPONENTS]
COMPONENT_JS = [f"components/{slug}/{slug}.js" for slug in COMPONENTS]
ASSET_FILES = {name: THEME_ROOT / name for name in (
    "theme-shell.css", "app-shell/shell.css", "app-shell/shell.js", "app-shell/fonts.css",
    *COMPONENT_CSS, *COMPONENT_JS,
)}
FONT_ROOT = THEME_ROOT / "flask-indexing-app/static"
ASSET_FILES["fonts/fonts.css"] = FONT_ROOT / "fonts/fonts.css"
ASSET_FILES.update({
    str(path.relative_to(FONT_ROOT)): path
    for path in (FONT_ROOT / "fonts").glob("*/*.ttf")
})
RECORD_ID = re.compile(r"\d{8}T\d{12}Z-[a-f0-9]{32}")


def valid_setting(field, value):
    if field in CHOICES:
        return isinstance(value, str) and value in CHOICES[field]
    if field in TOGGLES:
        return type(value) is bool
    _, minimum, maximum, _ = NUMBER_FIELDS[field]
    return (
        type(value) is int and minimum <= value <= maximum
        and (field != "control-height" or value == 0 or value >= 24)
    )


def settings_with_defaults(values):
    return {
        field: values[field] if field in values and valid_setting(field, values[field]) else default
        for field, default in DEFAULTS.items()
    }


def query_settings(args):
    values = dict(args)
    for field in NUMBER_FIELDS:
        if field in args:
            values[field] = args.get(field, type=int)
    for field in TOGGLES:
        values[field] = {"true": True, "false": False}.get(args.get(field))
    return settings_with_defaults(values)


def read_instance(path):
    if path.is_symlink() or not RECORD_ID.fullmatch(path.stem):
        return None
    try:
        record = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(record, dict) or record.get("id") != path.stem:
        return None
    if not (
        isinstance(record.get("font"), str)
        and isinstance(record.get("palette"), str) and record["palette"] in PALETTES
        and isinstance(record.get("created_at"), str)
    ):
        return None
    return {
        **record,
        **settings_with_defaults(record),
        **{
            field: record.get(field, "").strip()[:limit] if isinstance(record.get(field), str) else ""
            for field, limit in INSTANCE_TEXT_LIMITS.items()
        },
    }


def saved_instances(directory):
    # File names sort newest first, and each record is published atomically.
    return [
        record for path in sorted(directory.glob("*.json"), reverse=True)
        if (record := read_instance(path)) is not None
    ]


def write_instance(directory, selection):
    now = datetime.now(timezone.utc)
    record = {
        "id": f"{now:%Y%m%dT%H%M%S%fZ}-{uuid4().hex}",
        **selection,
        "created_at": now.isoformat(),
    }
    directory.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(mode="w", encoding="utf-8", dir=directory, delete=False) as stream:
        temporary_path = Path(stream.name)
        try:
            json.dump(record, stream, indent=2)
            stream.write("\n")
            stream.close()
            temporary_path.replace(directory / f"{record['id']}.json")
        finally:
            temporary_path.unlink(missing_ok=True)
    return record


def create_app(test_config=None):
    app = Flask(__name__, root_path=str(Path(__file__).resolve().parent))
    app.config.from_mapping(
        THEME_INSTANCE_DIR=THEME_ROOT / "theme-instance-data",
        MAX_CONTENT_LENGTH=4 * 1024,
    )
    if test_config is not None:
        app.config.update(test_config)

    app.jinja_loader = ChoiceLoader([
        app.jinja_loader,
        PrefixLoader({"components": FileSystemLoader(COMPONENTS_ROOT)}),
    ])

    def render_catalogue(selection, instances=(), saved_preview=None):
        return render_template(
            "index.html",
            groups=GROUPS,
            appearance=APPEARANCE,
            sizes=SIZES,
            number_fields=NUMBER_FIELDS,
            toggles=TOGGLES,
            instance_text_limits=INSTANCE_TEXT_LIMITS,
            selection=selection,
            instances=instances,
            saved_preview=saved_preview,
            component_css=COMPONENT_CSS,
            component_js=[path for path in COMPONENT_JS if ASSET_FILES[path].is_file()],
        )

    @app.get("/")
    def index():
        directory = Path(app.config["THEME_INSTANCE_DIR"])
        return render_catalogue(query_settings(request.args), instances=saved_instances(directory))

    @app.get("/saved-themes/<instance_id>")
    def preview_saved_theme(instance_id):
        if not RECORD_ID.fullmatch(instance_id):
            abort(404)
        directory = Path(app.config["THEME_INSTANCE_DIR"])
        instance = read_instance(directory / f"{instance_id}.json")
        if instance is None:
            abort(404)
        return render_catalogue(settings_with_defaults(instance), saved_preview=instance)

    @app.get("/theme-assets/<path:asset>")
    def theme_asset(asset):
        path = ASSET_FILES.get(asset)
        if path is None:
            abort(404)
        return send_from_directory(path.parent, path.name)

    @app.post("/api/theme-instances")
    def save_theme_instance():
        selection = request.get_json(silent=True)
        if not isinstance(selection, dict):
            return jsonify(error="Choose a valid font and color palette."), 400

        for field in DEFAULTS:
            if (field in selection or field in {"font", "palette"}) and not valid_setting(field, selection.get(field)):
                return jsonify(error=f"Choose a valid value for {field.replace('-', ' ')}."), 400
        values = settings_with_defaults(selection)
        for field, limit in INSTANCE_TEXT_LIMITS.items():
            value = selection.get(field, "")
            if not isinstance(value, str) or len(value.strip()) > limit:
                return jsonify(error=f"Theme {field} must be at most {limit} characters."), 400
            values[field] = value.strip()
        try:
            record = write_instance(Path(app.config["THEME_INSTANCE_DIR"]), values)
        except OSError:
            app.logger.exception("Could not save theme instance")
            return jsonify(error="The theme instance could not be saved. Try again."), 500
        return jsonify(**record, preview_url=url_for("preview_saved_theme", instance_id=record["id"])), 201

    return app


app = create_app()
