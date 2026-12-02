"""Create the loopback-only theme selector Flask app."""

from pathlib import Path

from flask import Flask

from app.api.selector import register_selector_routes
from app.services.selection import SelectionSession
from app.services.themes import Theme


def create_app(
    themes: dict[str, Theme], session: SelectionSession, default_path: Path,
    history_path: Path,
) -> Flask:
    app = Flask(__name__)
    app.config.update(
        MAX_CONTENT_LENGTH=1_000_000,
        TRUSTED_HOSTS=["127.0.0.1", "localhost"],
    )
    register_selector_routes(app, themes, session, default_path, history_path)
    return app
