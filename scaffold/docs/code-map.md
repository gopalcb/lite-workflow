# Code map

| File | Function | Responsibility |
| --- | --- | --- |
| `.codex/custom-tools/markdown_writer.py` | `write_markdown` | Creates parent directories if needed, writes Markdown as UTF-8, and returns the repository-relative saved path. |
| `.codex/custom-tools/ask_user_form.py` | `ask_user` | Displays a Tk window with one input per question and returns the submitted answers. |
| `.codex/custom-tools/ask_user_form.py` | `submit` | Collects and trims the input values and closes the window. This callback is local to `ask_user`. |

The scripts register their functions with FastMCP and start an MCP stdio server when run directly. Each declares its Python requirement and MCP dependency in inline script metadata. `.codex/config.toml` launches both scripts through `uv`.
