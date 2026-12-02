# Custom MCP smoke test

## Launch with uv

Each script declares `mcp>=1,<2` in inline metadata because it uses the MCP 1.x FastMCP import. The project configuration starts each script with `uv run --script`. It also passes `--managed-python` for the clarification form, which uses uv-managed Python 3.13 for Tkinter. uv provisions the script environments automatically, without a workspace `.venv` or manual activation.

Start Codex from the project root with `uv` on `PATH`. The clarification form needs a graphical desktop. Use the CLI fallback in [AGENTS.md](../AGENTS.md) if the form or writer is unavailable.

The clarification form runs Tk in a child process. The writer checks destination containment before writing.

If the user leaves the form unanswered for 600 seconds, it closes and returns an empty answer set. The MCP call timeout is 610 seconds to allow the tool to close the form and return the result. [MCP configuration template](../../config.toml)

After the servers start once, run the following commands from the repository root to get the interpreter paths. In VS Code, select the corresponding script interpreter through Python Environments. If VS Code prompts for an interpreter path, use the path printed by uv.

```sh
uv python find --script .codex/custom-tools/markdown_writer.py
uv python find --managed-python --script .codex/custom-tools/ask_user_form.py
```

## Verify the tools

- Use the Markdown writer to write UTF-8 text to a temporary file in the workspace. Write new text to the same path and check the result.
- Open the clarification form with a test question. Confirm that Submit closes the window and returns the answer.
- Open the selector in the managed Chrome window. Preview a theme, go back to the cards, choose **Select**, and choose **Save**. Confirm the page heading and tab title show the local model ID. Check that indexing finishes and the MCP result includes the call ID and the record ID.
- If the tools are missing, check the workspace MCP registration and start a fresh Codex session. If the form cannot open, check that its uv-managed interpreter includes Tkinter.

## Local tool call data

The workspace tools write per-tool JSON logs in `.codex/custom-tools/tool-calling-data/`. Each logical call has a UUID and records its input, status, and output when available.

| File | Contents |
| --- | --- |
| `ask_user_form.json` | Clarification questions and returned answers. |
| `markdown_writer.json` | Requested destination and Markdown content, and the saved path when successful. |
| `frontend_theme_selector.json` | Picker launches and completed selection results. |
| `theme-selections.sqlite3` | Completed theme selections, linked to the picker call and the generated project theme files. |

A theme picker uses the same `tool_call_id` from launch through indexing. Polling `wait_for_selection` reads the current status. On completion, the log associates the call with the saved `selection_record_id`. Runtime files in this directory are ignored by Git. They can contain user inputs and tool outputs.
