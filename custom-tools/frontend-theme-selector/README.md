# Frontend theme selector

The selector serves a text-only gallery of saved reusable theme builder instances on loopback and opens it in Selenium-managed Chrome. The zsh launch hook opens the gallery when a new interactive Codex CLI session starts in an initialized project with incomplete theme setup. A trusted native project hook also checks direct CLI launches. MCP calls reuse an active picker and provide the first-UI-build fallback.

Choose **Select**, then **Save**. The indexing tab reports progress as a local model writes one usage sentence per component. A completed run writes `project-theme-indexing.md`, replaces the assets directly in `project-theme/`, and sets `configured: true` in `.agents/state.json`.

To open the picker from the project root, run:

```sh
uv run --script .codex/custom-tools/frontend-theme-selector/selector.py --serve
```

See the [custom tool calling rules](../../rules/custom-tool-calling-rules.md#frontend-theme-selector).
