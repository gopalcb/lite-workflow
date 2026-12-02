"""Render theme cards and catalogues and accept a selection once."""

import re
from pathlib import Path

from flask import Flask, Response, abort, jsonify, render_template, request, send_file
from werkzeug.exceptions import HTTPException

from app.services.history import SelectionHistory
from app.services.selection import SelectionSession, parse_selection
from app.services.themes import Theme, read_default, write_default
from tool_call_log import record

BODY_START = re.compile(r"<body\b[^>]*>", re.IGNORECASE)
BODY_END = re.compile(r"</body\s*>", re.IGNORECASE)
ASSET_EXTENSIONS = {
    ".avif", ".css", ".gif", ".jpeg", ".jpg", ".js", ".json", ".mjs",
    ".otf", ".png", ".svg", ".ttf", ".webp", ".woff", ".woff2",
}


def register_selector_routes(
    app: Flask,
    themes: dict[str, Theme],
    session: SelectionSession,
    default_path: Path,
    history_path: Path,
) -> None:
    prefix = f"/pick/{session.token}"
    history = SelectionHistory(history_path)

    @app.after_request
    def protect_response(response: Response) -> Response:
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Cache-Control"] = "no-store"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; script-src 'self' 'unsafe-inline'; "
            "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
            "font-src 'self' data: https://fonts.gstatic.com; img-src 'self' data:; "
            "base-uri 'none'; form-action 'none'; frame-ancestors 'none'"
        )
        return response

    @app.errorhandler(HTTPException)
    def handle_http_error(error: HTTPException) -> tuple[Response, int]:
        return jsonify(error=error.description), error.code or 500

    def find_theme(theme_id: str) -> Theme:
        if theme_id not in themes:
            abort(404, "Theme not found.")
        return themes[theme_id]

    @app.get(prefix + "/")
    def gallery() -> str:
        return render_template(
            "gallery.html",
            themes=themes.values(),
            default_theme=read_default(default_path, themes),
            records=history.list(),
            active_id=session.active_id,
        )

    @app.get(prefix + "/themes/<theme_id>/")
    def preview(theme_id: str) -> str:
        theme = find_theme(theme_id)
        path = theme.asset("index.html")
        if path is None:
            abort(404, "Theme catalogue not found.")
        try:
            catalogue = path.read_text(encoding="utf-8")
        except (OSError, UnicodeError):
            abort(422, "Theme catalogue could not be read.")

        overlay = render_template(
            "overlay.html", theme=theme, default_theme=read_default(default_path, themes)
        )
        notice = render_template("workflow_notice.html")
        body = BODY_START.search(catalogue)
        if body:
            position = body.end()
            catalogue = catalogue[:position] + notice + catalogue[position:]
        else:
            overlay = notice + overlay

        # Place the controls after the catalogue scripts.
        endings = list(BODY_END.finditer(catalogue))
        if not endings:
            return catalogue + overlay
        position = endings[-1].start()
        return catalogue[:position] + overlay + catalogue[position:]

    @app.get(prefix + "/themes/<theme_id>/<path:asset>")
    def theme_asset(theme_id: str, asset: str) -> Response:
        if Path(asset).suffix.lower() not in ASSET_EXTENSIONS:
            abort(404)
        path = find_theme(theme_id).asset(asset)
        if path is None:
            abort(404)
        return send_file(path)

    def read_submission() -> dict:
        origin = request.headers.get("Origin")
        if origin and origin != request.host_url.rstrip("/"):
            abort(403, "Submit from the theme selector.")
        if not request.is_json:
            abort(415, "Expected a JSON selection.")
        payload = request.get_json()
        if not isinstance(payload, dict):
            abort(400, "Expected a JSON object.")
        return payload

    @app.post(prefix + "/themes/<theme_id>/submit")
    def submit(theme_id: str) -> tuple[Response, int]:
        theme = find_theme(theme_id)
        try:
            selection = parse_selection(read_submission(), theme)
        except ValueError as error:
            return jsonify(error=str(error)), 400

        with session.lock:
            if session.ready.is_set():
                abort(409, "The theme selector session is closed.")
            record_id = history.add(session.call_id, selection)
            session.active_id = record_id
        return jsonify(status="stored", selection_id=record_id), 201

    @app.post(prefix + "/finalize")
    def finalize() -> tuple[Response, int]:
        record_id = read_submission().get("selection_id")
        if not isinstance(record_id, str) or not re.fullmatch(r"[a-f0-9]{32}", record_id):
            abort(400, "Choose a saved selection first.")
        with session.lock:
            if session.result is not None:
                if session.finalized_id == record_id:
                    return jsonify(status="submitted"), 200
                return jsonify(error="A theme has already been submitted."), 409
            if session.ready.is_set():
                abort(410, "The theme selector session has expired.")
            selection = history.get(record_id)
            if selection is None:
                abort(404, "Selection not found.")
            theme = find_theme(selection["theme"]["id"])
            selection["theme"] = theme.reference()
            if selection["saved_as_default"]:
                try:
                    write_default(default_path, theme)
                except OSError:
                    app.logger.exception("Could not save the default theme")
                    return jsonify(error="Could not save the default theme."), 500
            record(
                "frontend_theme_selector", session.call_id, status="submitted",
                selection_record_id=record_id, output=selection,
            )
            session.result = selection
            session.finalized_id = record_id
            session.ready.set()
        return jsonify(status="submitted"), 201
