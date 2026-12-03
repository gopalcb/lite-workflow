# Code map

| File | Function | Responsibility |
| --- | --- | --- |
| `codex-init`, `scaffold/gitignore` | `install_from_git`, `template_files`, `plan_install`, `merge_ignore_rules` | Clone Lite Workflow, map templates to the project, skip checkout-only docs, and merge the Git ignore rules. |
| `.codex/custom-tools/markdown_writer.py` | `write_markdown`, `save_markdown` | Records the call, checks workspace containment before writing Markdown as UTF-8, and returns the workspace-relative saved path. |
| `.codex/custom-tools/ask_user_form.py` | `ask_user`, `collect_answers`, `main` | Records questions and answers, launches the form in a separate Python process, and dispatches MCP stdio or the child form process. |
| `.codex/custom-tools/ask_user_form.py` | `show_form` | Runs the **Agent: Clarification Needed** window in the child process, shows the questions, and returns trimmed answers on Submit or an empty result after 600 seconds. |
| `.codex/custom-tools/tool_call_log.py` | `start`, `record` | Assigns logical call UUIDs and atomically updates each tool's JSON history with its input, status, and output. |
| `.codex/config.toml` | `mcp_servers.ask_user_form` | Sets a 610-second MCP call timeout so the form can close and return its result. |

Paths in the tables show the installed project layout. In this checkout the configuration, hooks, and tools live at the repository root. The scripts register their functions with FastMCP and declare their dependencies in inline script metadata. `.codex/config.toml` launches the workspace tools through `uv`. JSON logs and the theme selection database live in the ignored `.codex/custom-tools/tool-calling-data/` directory.

## Frontend theme selector

| File | Entry point | Responsibility |
| --- | --- | --- |
| `.codex/hooks.json`, `.codex/hooks/frontend-theme-start.py` | `SessionStart`, `shell_project`, `launch_picker` | Check whether the interactive CLI launch needs theme setup and start the Selenium worker in the background. The installer also copies the zsh launch hook and its Python entry point to the user's config directory. |
| `.codex/custom-tools/frontend-theme-selector/selector.py` | `serve_picker`, `open_selector`, `wait_for_selection`, `get_default_theme` | Run one tokenized loopback picker per project, launch Selenium, share picker information with MCP, and return completed theme files. |
| `.codex/custom-tools/frontend-theme-selector/app/__init__.py`, `app/api/selector.py` | `create_app`, `register_selector_routes` | Render the gallery and preview, serve library assets, validate saves, and report the active model and indexing progress. |
| `.codex/custom-tools/frontend-theme-selector/app/services/themes.py` | `ThemeLibrary` | Normalize saved theme instances using the builder settings and resolve catalogue components and assets. |
| `.codex/custom-tools/frontend-theme-selector/app/services/indexing.py` | `LocalModel.describe`, `index_components`, `install_theme`, `publish_theme` | Request one usage sentence per component, generate the index, and replace the theme in `project-theme/`. Restore the previous assets and index if publishing fails. |
| `.codex/custom-tools/frontend-theme-selector/app/services/project_state.py` | `read_state`, `read_theme`, `write_atomic` | Read and validate project theme references and atomically update project files. |
| `.codex/custom-tools/frontend-theme-selector/app/services/selection.py`, `app/services/history.py` | `SelectionSession`, `SelectionHistory` | Track the model and timestamped browser events, coordinate the MCP handoff, and record completed selections in SQLite. |
| `.codex/custom-tools/frontend-theme-selector/app/templates/`, `app/static/` | Gallery, preview, and indexing tab | Apply the shared theme shell and component styles, open indexing in a new tab, and show model status, a live scrollable log, and retry. |

## Local Playwright UI testing

Paths below are relative to `.codex/custom-tools/playwright-ui-tool/`.

| File | Entry point | Responsibility |
| --- | --- | --- |
| `server.py` | `run_ui_check` | Receives UI test and debugging tasks from the main agent over MCP and returns the run report. |
| `schema.py`, `config.yaml` | `RunContext`, `BrowserStep`, `Target`, `load_config` | Validate task context, action names and locator shapes, and loopback addresses. Set the default Qwen model, browser mode, and run limits. |
| `runner.py` | `Run.execute`, `Run.probe`, `Run.explore`, `Run.checks` | Coordinates browser checks and local-model decisions, appends observations to the evidence log, and derives criterion outcomes from browser assertions. |
| `report.py` | `render_report` | Returns the report, criterion outcomes, and artifact paths to the calling agent. |
| `local_model.py` | `decide`, `Decision`, `Interpretation` | Requests and validates browser action batches or a final interpretation from the configured loopback model. |
| `playwright_client.py` | `launch_browser`, `PlaywrightBrowser.call` | Starts the pinned Playwright MCP process and sends structured steps to the workspace browser adapter. |
| `browser.js` | `runBrowserStep` | Runs browser interactions and assertions, installs diagnostic observers, inspects DOM and CSS, and saves screenshots. |
| `tests/smoke.py` | `Fixture`, `run` | Exercises the registered MCP tool with exploratory, scripted, and model-unavailable scenarios. |
