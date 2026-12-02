# Frontend theme selector

The `frontend-theme-selector` MCP server launches a Flask picker at `127.0.0.1:2026` and opens a dedicated Google Chrome session through Selenium. The workspace [MCP configuration](../.codex/config.toml) starts the [selector entry point](../.codex/custom-tools/frontend-theme-selector/selector.py) with `uv`.

## When to open the picker

Edit the [Frontend theme selection](../AGENTS.md#frontend-theme-selection) section in `AGENTS.md` to change when Codex opens the picker or how it uses the selection. The [MCP configuration](../.codex/config.toml) controls how Codex starts the tool.

- For a project's first UI build, use `get_default_theme` to check for a saved theme. When there is no default, call `open_selector`.
- When the user explicitly asks to open the selector, call `open_selector`.
- When working on an existing UI, use the project's established theme and components. Open the picker only on request.

`open_selector` returns the browser URL, a session selection ID, and a `tool_call_id`. Share the URL with the user and call `wait_for_selection` with the session selection ID. Repeat while it returns `pending`. When it returns `submitted`, continue using the theme directory, available guide and theme files, selected elements, and usage instructions in the `selection` payload. The response adds the same `tool_call_id` and the chosen `selection_record_id`.

A blue **INFO** notice appears at the top of the gallery and each preview. It explains that Codex opens the selector through a custom workflow that the workspace owner builds and operates. The selector adds the notice when it serves the page, leaving the theme files intact.

The gallery opens each catalogue in the same tab. With **Inspect components** enabled, hover or focus highlights an example. Click it or activate it with the keyboard to add a usage instruction. Select multiple examples and reopen any selection to edit or remove it. Turn off inspection to interact with the demo. The bottom form accepts **Other instructions** and submits the theme even when no elements are selected.

**Submit** saves a draft to the local SQLite history and returns to the gallery in the same tab. Open **Selection data** to review the current draft or choose an earlier selection. **Save and close** finalizes the chosen record, returns it to Codex, and closes the Selenium-managed Chrome session.

## Library and preferences

The default library is `~/workspace/codex-plugins/ui-theme-libs`. The picker reads immediate theme directories that contain a valid `manifest.json` and an `index.html` catalogue. Set `FRONTEND_THEME_LIBRARY` in the MCP server environment to use another local library. The picker adds its controls to the catalogue response when it serves the page.

**Set as default theme** records the preference on the draft. **Save and close** applies that preference from the chosen record. The selector stores the default ID in `.frontend-theme-default.json` at the workspace root until another theme is saved as default or the file is removed.

The selection history is in `.codex/custom-tools/tool-calling-data/theme-selections.sqlite3`. It includes submitted drafts so they can be chosen in later picker sessions. The [tool log guide](custom-mcp-smoke-test.md#local-tool-call-data) lists the related JSON logs.

## Troubleshooting

| Symptom | Check |
| --- | --- |
| Codex has no selector tools | Start a new Codex session in the workspace so it reads the project MCP registration. |
| Picker does not open | Confirm Google Chrome is installed and Selenium can start a compatible ChromeDriver. |
| No usable catalogues | Confirm the library directory is readable and each bundle has `manifest.json` with a valid ID and name and a readable `index.html`. |
| Port 2026 is unavailable | Close another selector or process holding the port and open the picker again. |
| Selection expired | Open a new selector session. The browser URL expires after 15 minutes. |

To try the browser flow from a terminal in the workspace root, run:

```sh
uv run --script .codex/custom-tools/frontend-theme-selector/selector.py --serve
```

Submit a draft in the managed Chrome window. Select it in **Selection data** and choose **Save and close** to print the chosen selection as JSON. For a handoff to the current Codex task, start the picker through MCP.
