# Code map

| File | Function | Responsibility |
| --- | --- | --- |
| `.codex/custom-tools/markdown_writer.py` | `write_markdown`, `save_markdown` | Records the call, checks workspace containment before writing Markdown as UTF-8, and returns the workspace-relative saved path. |
| `.codex/custom-tools/ask_user_form.py` | `ask_user`, `collect_answers`, `main` | Records questions and answers, launches the form in a separate Python process, and dispatches MCP stdio or the child form process. |
| `.codex/custom-tools/ask_user_form.py` | `show_form` | Runs the **Agent: Clarification Needed** window in the child process, displays the workspace workflow notice, and returns trimmed answers on Submit or an empty result after 600 seconds. |
| `.codex/custom-tools/tool_call_log.py` | `start`, `record` | Assigns logical call UUIDs and atomically updates each tool's JSON history with its input, status, and output. |
| `.codex/config.toml` | `mcp_servers.ask_user_form` | Sets a 610-second MCP call timeout so the form can close and return its result. |

The scripts register their functions with FastMCP and declare their dependencies in inline script metadata. `.codex/config.toml` launches the workspace tools through `uv`. JSON logs and the theme selection database live in the ignored `.codex/custom-tools/tool-calling-data/` directory.

## Frontend theme selector

Paths below are relative to `.codex/custom-tools/frontend-theme-selector/`.

| File | Entry point | Responsibility |
| --- | --- | --- |
| `selector.py` | `open_selector`, `wait_for_selection`, `get_default_theme`, `PendingPicker` | Runs the loopback server and Selenium Chrome session, returns the finalized selection with call and record IDs, and reads the saved preference without opening the picker. |
| `app/__init__.py` | `create_app` | Configures the Flask app and registers the session routes. |
| `app/api/selector.py` | `register_selector_routes` | Renders gallery, selection history, and previews, serves contained assets, saves drafts, and finalizes the chosen record and its default preference. |
| `app/services/themes.py` | `discover_themes`, `Theme.reference`, `read_default`, `write_default` | Reads library manifests, resolves theme file references and persists the default theme ID. |
| `app/services/selection.py` | `parse_selection`, `SelectionSession` | Validates selected elements and notes, and coordinates the browser submission with the waiting agent. |
| `app/services/history.py` | `SelectionHistory` | Stores and retrieves SQLite selection drafts using selection record and tool call IDs. |
| `app/templates/gallery.html`, `app/templates/overlay.html`, `app/static/selector.css` | Gallery and preview controls | Render thumbnail cards, selection review and finalization controls, the fixed submit bar, and the note dialog. |
| `app/templates/workflow_notice.html` | Shared INFO notice | Explains the workspace owner's role in operating the custom selector and its workflow. Appears in the gallery and previews. |
| `app/static/selector.js` | `findExample`, `describe`, `openNote`, submit handler | Highlights examples, derives element references, saves or removes notes, and returns to the gallery after saving a draft. |
| `app/static/gallery.js` | Selection history and finalization handlers | Opens selection history, tracks the chosen draft, and sends the final selection to the server. |
