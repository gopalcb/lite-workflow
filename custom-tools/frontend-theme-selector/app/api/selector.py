"""Render theme instances and run indexing in a background thread."""

import sqlite3
from pathlib import Path
from threading import Thread
from time import monotonic

from flask import Flask, Response, abort, jsonify, render_template, request, send_file, url_for
from werkzeug.exceptions import HTTPException

from app.services.history import SelectionHistory
from app.services.indexing import IndexingError, LocalModel, install_theme
from app.services.selection import Selection, SelectionSession
from app.services.themes import PICKER_SETTINGS, Theme, ThemeLibrary
from tool_call_log import record


def register_selector_routes(
    app: Flask, library: ThemeLibrary, session: SelectionSession, project: Path, history_path: Path,
) -> None:
    prefix = f"/pick/{session.token}"
    themes = library.discover()
    total = len(library.components)
    history = SelectionHistory(history_path)

    @app.after_request
    def protect_response(response: Response) -> Response:
        response.headers.update({
            "Referrer-Policy": "no-referrer",
            "X-Content-Type-Options": "nosniff",
            "X-Frame-Options": "DENY",
            "Cache-Control": "no-store",
            "Content-Security-Policy": (
                "default-src 'self'; style-src 'self' 'unsafe-inline'; "
                "base-uri 'none'; form-action 'self'; frame-ancestors 'none'"
            ),
        })
        return response

    @app.errorhandler(HTTPException)
    def handle_http_error(error: HTTPException) -> tuple[Response, int]:
        return jsonify(error=error.description), error.code or 500

    def render_page(template: str, **context: object) -> str:
        settings = context.pop("settings", PICKER_SETTINGS)
        return render_template(
            template, settings=settings, variables=library.variables(settings),
            picker_assets=library.picker_assets, **context,
        )

    def find_theme(theme_id: str) -> Theme:
        if theme_id not in themes:
            abort(404, "Theme not found.")
        return themes[theme_id]

    @app.get(prefix + "/")
    def gallery() -> str:
        return render_page("gallery.html", themes=themes.values())

    @app.get(prefix + "/preview/<theme_id>")
    def preview(theme_id: str) -> str:
        theme = find_theme(theme_id)
        builder = library.builder
        return render_page(
            "preview.html", theme=theme, settings=theme.settings, groups=builder.GROUPS,
            component_css=builder.COMPONENT_CSS,
            component_js=[path for path in builder.COMPONENT_JS if library.asset(path)],
        )

    @app.get("/theme-assets/<path:name>")
    def theme_asset(name: str) -> Response:
        path = library.asset(name)
        if path is None:
            abort(404)
        return send_file(path)

    @app.get(prefix + "/indexing")
    def indexing_page() -> str:
        with session.lock:
            theme = session.theme
            model_name = session.model_name
        if theme is None:
            abort(404, "Choose a theme to index.")
        return render_page(
            "indexing.html", theme=theme, total=total, model_name=model_name or "Unavailable",
        )

    @app.get(prefix + "/status")
    def indexing_status() -> Response:
        return jsonify(session.snapshot(total, include_logs=request.args.get("logs") == "1"))

    def run_indexing(theme: Theme, model: LocalModel) -> None:
        try:
            session.log(f"Started {theme.name} with {model.model} for {total} components.")
            reference = install_theme(project, library, theme, model, session.progress, session.log)
            result: Selection = {
                "theme": {key: str(project / value) if key not in {"id", "name"} else value
                          for key, value in reference.items()},
                "elements": [], "other_instruction": "", "saved_as_default": True,
            }
        except Exception as error:
            message = "Project theme files could not be generated. Check the local assets and try again."
            if isinstance(error, IndexingError):
                message = str(error)
            else:
                app.logger.exception("Indexing could not publish a project theme")
            session.log(f"Indexing failed: {message}")
            with session.lock:
                session.status = "failed"
                session.error = message
                session.updated_at = monotonic()
            return

        record_id = ""
        try:
            record_id = history.add(session.call_id, result)
            record(
                "frontend_theme_selector", session.call_id, status="submitted",
                selection_record_id=record_id, output=result,
            )
        except (OSError, ValueError, sqlite3.Error):
            app.logger.exception("Could not record the completed project theme selection")
        with session.lock:
            session.result = result
            session.status = "submitted"
            session.finalized_id = record_id
            session.updated_at = monotonic()

    def require_local_origin() -> None:
        origin = request.headers.get("Origin")
        if origin and origin != request.host_url.rstrip("/"):
            abort(403, "Submit from the theme selector.")

    @app.post(prefix + "/retire")
    def retire() -> tuple[Response, int]:
        require_local_origin()
        with session.lock:
            if session.status != "submitted":
                abort(409, "The theme selection is still active.")
            session.closing = True
        return jsonify(status="closing"), 202

    @app.post(prefix + "/save")
    def save() -> tuple[Response, int]:
        require_local_origin()
        payload = request.get_json()
        if not isinstance(payload, dict) or not isinstance(theme_id := payload.get("theme_id"), str):
            abort(400, "Choose a theme to save.")
        theme = find_theme(theme_id)
        with session.lock:
            if session.status in {"indexing", "submitted"}:
                if session.theme != theme:
                    abort(409, "A theme has already been saved in this session.")
            else:
                session.theme = theme
                session.status = "indexing"
                session.completed = 0
                session.current = ""
                session.logs.clear()
                session.error = ""
                session.updated_at = monotonic()
                try:
                    model = LocalModel(project)
                except IndexingError as error:
                    session.model_name = ""
                    session.status = "failed"
                    session.error = str(error)
                else:
                    session.model_name = model.model
                    Thread(target=run_indexing, args=(theme, model), daemon=True).start()
        return jsonify(url=url_for("indexing_page")), 202
