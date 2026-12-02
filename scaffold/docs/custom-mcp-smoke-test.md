# Custom MCP smoke test

## Launch with uv

Each script declares `mcp>=1,<2` in inline metadata because it uses the MCP 1.x FastMCP import. The project configuration starts each script with `uv run --script`. It also passes `--managed-python` for the clarification form, which uses uv-managed Python 3.13 for Tkinter. uv provisions the script environments automatically, without a workspace `.venv` or manual activation.

Start Codex from the project root with `uv` on `PATH`. The clarification form needs a graphical desktop. Use the CLI fallback in [AGENTS.md](../AGENTS.md) if the form or writer is unavailable.

After the servers start once, run the following commands from the repository root to get the interpreter paths. In VS Code, select the corresponding script interpreter through Python Environments. If VS Code prompts for an interpreter path, use the path printed by uv.

```sh
uv python find --script .codex/custom-tools/markdown_writer.py
uv python find --managed-python --script .codex/custom-tools/ask_user_form.py
```

## Validation with inline dependencies

Both servers initialized and listed their tools using the exact commands in `.codex/config.toml`. The Markdown writer created a nested Markdown file, preserved UTF-8 bytes, and overwrote the file on a second call. The test removed its output. The clarification form exposed the expected question input schema. The live popup submission was covered by the original smoke test below.

Both interpreter paths returned by uv imported FastMCP from MCP 1.30.0. The repository had no workspace `.venv` after validation. A fresh Codex session discovered both tools and saved the code map through the registered Markdown writer.

## Original smoke test

Before the uv setup above, `codex mcp list` showed both servers as enabled. Neither tool appeared among the callable tools in that session, so the smoke test connected to the server processes directly over MCP stdio.

| Tool | Configured startup | Smoke-test result |
| --- | --- | --- |
| `markdown_writer.write_markdown` | `uv run --with mcp` selected MCP 2.x, which lacks the `mcp.server.fastmcp` import used by the tool. | A temporary `mcp<2` override let the client initialize, list, and call the tool. The first write created a nested directory and preserved UTF-8 bytes. The second call overwrote the same file. The test removed its output. |
| `ask_user_form.ask_user` | The Python interpreter selected by the configured command lacks `_tkinter`, so the server exited during startup. | Temporary overrides for uv-managed Python 3.13.18 with Tk 9.0 and `mcp<2` let the client initialize, list, and call the tool. The user submitted `verified` in the live popup, and the client received the expected answer over MCP. |

The smoke test used temporary launch overrides and left the project MCP configuration untouched.
