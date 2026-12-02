# Custom tool calling rules

Use the registered tool schemas for parameters and check the returned results. Start Codex at the project root with `uv` on `PATH`. [MCP configuration](../config.toml)

## Clarification form

- Call `ask_user_form.ask_user` for required clarification. If the form fails, is unavailable, or closes early, ask the remaining questions in the CLI and wait before continuing the affected work.

## Markdown writer

- Call `markdown_writer.write_markdown` with the project-relative `file_path` and full `content`. [Planning rules](planning-rules.md)
- If saving fails or the writer is unavailable, show the plan in the CLI and wait for the review decision when due. Save it when writing becomes available.

## Frontend theme selector

1. Before the first UI build, call `frontend_theme_selector.get_default_theme`. Use the saved theme, or call `frontend_theme_selector.open_selector` if none exists. Open it on request. For other UI work, follow existing project patterns.
2. Share the picker URL and poll `frontend_theme_selector.wait_for_selection` with the returned `selection_id` while `pending` or `indexing`.
3. On `failed`, use the error to recover and retry in the indexing tab. On `expired`, reopen if needed.
4. On `submitted`, read `project-theme-indexing.md` and reuse the relevant app shell, stylesheet, and components from `project-theme/`.

The picker needs Chrome and uses `.codex/custom-tools/static-theme-builder/` by default. Set `FRONTEND_THEME_LIBRARY` for a different builder. For startup errors, check `.codex/custom-tools/tool-calling-data/.theme-picker.log`.

## Static theme builder

This is a manual tool for creating reusable theme presets. Launch it only if the user explicitly asks to run it. From the project root:

```sh
cd .codex/custom-tools/static-theme-builder/flask-indexing-app
uv run --no-project --with-requirements requirements.txt flask --app app run --host 127.0.0.1 --port 5000
```

Open `http://127.0.0.1:5000`. [Builder README](../custom-tools/static-theme-builder/README.md)

## Playwright UI testing

- Call `playwright_ui_tool.run_ui_check` with a loopback URL, goal, testing or debugging mode, and observable criteria. Include reproduction steps, actual locators, and relevant console, API, or theme details.
- Use trusted local apps and synthetic inputs. Check `status`, `verdict`, and assertion evidence before reporting results. An `unverified` criterion needs an explicit assertion. Review reports and screenshots under `.codex/custom-tools/playwright-ui-tool/artifacts/` before sharing.
- If dependencies are missing, run `npm ci` and `./node_modules/.bin/playwright install chromium` from `.codex/custom-tools/playwright-ui-tool/`. Start the model in the MLX environment using the configured model and port. The theme indexer shares these model settings. [Tool configuration](../custom-tools/playwright-ui-tool/config.yaml)

```sh
mlx_lm.server --host 127.0.0.1 --port 8080 --model mlx-community/Qwen3.5-9B-4bit
```
