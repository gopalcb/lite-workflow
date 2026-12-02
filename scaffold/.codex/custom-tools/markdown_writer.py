# /// script
# requires-python = ">=3.10"
# dependencies = ["mcp>=1,<2"]
# ///

"""Serve the repository Markdown writer over MCP stdio."""

from pathlib import Path

from mcp.server.fastmcp import FastMCP

mcp = FastMCP('markdown-writer')


@mcp.tool()
def write_markdown(file_path: str, content: str) -> str:
    """Create or update a Markdown file at the specified repository-relative path."""
    repo_root = Path.cwd().resolve()
    target = (repo_root / file_path).resolve()

    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding='utf-8')
    return f'Saved {target.relative_to(repo_root)}'


if __name__ == '__main__':
    mcp.run()
