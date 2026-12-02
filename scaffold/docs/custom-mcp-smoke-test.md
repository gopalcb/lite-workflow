# Custom MCP smoke test

## Launch with uv

Each script declares `mcp>=1,<2` in inline metadata because it uses the MCP 1.x FastMCP import. The project configuration starts each script with `uv run --script`. It also passes `--managed-python` for the clarification form, which uses uv-managed Python 3.13 for Tkinter. uv provisions the script environments automatically, without a workspace `.venv` or manual activation.

Start Codex from the project root with `uv` on `PATH`. The clarification form needs a graphical desktop. Use the CLI fallback in [AGENTS.md](../AGENTS.md) if the form or writer is unavailable.

The clarification form runs Tk in a child process. The writer checks destination containment before writing.

The **Agent: Clarification Needed** window shows an **INFO** notice above the questions. It explains that Codex called a workspace tool and that the workspace owner builds and operates the form and its workflow independently of Codex's built-in tools. [`show_form`](../.codex/custom-tools/ask_user_form.py)

If the user leaves the form unanswered for 600 seconds, it closes and returns an empty answer set. The MCP call timeout is 610 seconds to allow the tool to close the form and return the result. [MCP configuration](../.codex/config.toml)

After the servers start once, run the following commands from the repository root to get the interpreter paths. In VS Code, select the corresponding script interpreter through Python Environments. If VS Code prompts for an interpreter path, use the path printed by uv.

```sh
uv python find --script .codex/custom-tools/markdown_writer.py
uv python find --managed-python --script .codex/custom-tools/ask_user_form.py
```

## Verify the tools

- Use the Markdown writer to write UTF-8 text to a temporary file in the workspace. Write new text to the same path and check the result.
- Open the clarification form with a test question. Confirm that Submit closes the window and returns the answer.
- Open the theme selector in the managed Chrome window. Submit a draft, reopen **Selection data**, and choose **Save and close**. Confirm the resulting selection includes both the call ID and the record ID. [Frontend theme selector](frontend-theme-selector.md)
- If the tools are missing, check the workspace MCP registration and start a fresh Codex session. If the form cannot open, check that its uv-managed interpreter includes Tkinter.

## Local tool call data

The workspace tools write per-tool JSON logs in `.codex/custom-tools/tool-calling-data/`. Each logical call has a UUID and records its input, status, and output when available.

| File | Contents |
| --- | --- |
| `ask_user_form.json` | Clarification questions and returned answers. |
| `markdown_writer.json` | Requested destination and Markdown content, and the saved path when successful. |
| `frontend_theme_selector.json` | Selector opens and default-theme lookups, including the final selection on completion. |
| `theme-selections.sqlite3` | Theme drafts and their usage instructions, linked to the picker call that saved them. |

A theme picker uses the same `tool_call_id` from open through finalization. Polling `wait_for_selection` does not create a new log record. Finalization associates the call with the chosen `selection_record_id`, which can come from a previous picker session. Runtime files in this directory are ignored by Git. They can contain user inputs and tool outputs.
