"""Create the loopback theme selector Flask app."""

from pathlib import Path

from flask import Flask
from jinja2 import ChoiceLoader, FileSystemLoader, PrefixLoader

from app.api.selector import register_selector_routes
from app.services.selection import SelectionSession
from app.services.themes import ThemeLibrary


def create_app(
    library: ThemeLibrary, session: SelectionSession, project: Path, history_path: Path,
) -> Flask:
    app = Flask(__name__)
    app.config.update(MAX_CONTENT_LENGTH=4096, TRUSTED_HOSTS=["127.0.0.1", "localhost"])
    app.jinja_loader = ChoiceLoader([
        app.jinja_loader,
        PrefixLoader({
            "builder": FileSystemLoader(library.root / "flask-indexing-app/templates"),
            "components": FileSystemLoader(library.root / "components"),
        }),
    ])
    register_selector_routes(app, library, session, project.resolve(), history_path)
    return app
