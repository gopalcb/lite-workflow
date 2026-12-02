# /// script
# requires-python = ">=3.10"
# dependencies = ["mcp>=1,<2"]
# ///

"""Serve the repository Markdown writer over MCP stdio."""

from pathlib import Path

from mcp.server.fastmcp import FastMCP
from tool_call_log import record, start

mcp = FastMCP('markdown-writer')


@mcp.tool()
def write_markdown(file_path: str, content: str) -> str:
    """Create or update a Markdown file at the specified repository-relative path."""
    call_id = start("markdown_writer", file_path=file_path, content=content)
    try:
        saved = save_markdown(file_path, content)
    except (OSError, ValueError) as error:
        record("markdown_writer", call_id, status="failed", error=type(error).__name__)
        raise
    record("markdown_writer", call_id, status="saved", output=saved)
    return saved


def save_markdown(file_path: str, content: str) -> str:
    repo_root = Path.cwd().resolve()
    target = (repo_root / file_path).resolve()
    if not target.is_relative_to(repo_root):
        raise ValueError("The Markdown path must be within the workspace.")

    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding='utf-8')
    return f'Saved {target.relative_to(repo_root)}'


if __name__ == '__main__':
    mcp.run()
