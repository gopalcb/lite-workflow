# Frontend theme selector

This Flask tool serves the catalogue picker on loopback port 2026 and opens it in Selenium-managed Chrome. It discovers
immediate subdirectories with a valid `manifest.json` and `index.html` under
`~/workspace/codex-plugins/ui-theme-libs`. Set `FRONTEND_THEME_LIBRARY` on
the MCP server to point to another trusted local library.

## Codex workflow

Start a new Codex session in the workspace so it loads the MCP registration
from `.codex/config.toml`.

1. For the first UI build in a project, use `get_default_theme` and apply an
   existing default. If there is no default, call `open_selector`. Call
   `open_selector` whenever the user explicitly asks to open the selector.
2. Share the URL returned by `open_selector` so the user can open it if their
   browser was not launched. Call `wait_for_selection` with the selection ID
   and repeat while it returns `pending`.
3. On submission, continue the active UI task using the returned theme guide,
   tokens, styles, component references, and usage instructions. When the user
   only asked to open the selector, report the selection and apply it to any
   requested UI work.
4. For UI changes in an existing project, follow the project's established
   theme and components. Open the picker for these changes only on request.

The user can switch off **Inspect components** to interact with a live demo.
Turn it back on to capture a component. Reopening the same component lets the
user edit or remove its usage instruction. **Set as default theme** stores the
theme ID in `.frontend-theme-default.json` at the workspace root. The picker
session expires after 15 minutes.

## Run from a terminal

```sh
uv run --script .codex/custom-tools/frontend-theme-selector/selector.py --serve
```

Submit stores a draft and returns to the gallery. Use Selection data to review or reuse a draft. Save and close prints the selected record as JSON. The Codex MCP server mode passes the same result to the calling agent.
