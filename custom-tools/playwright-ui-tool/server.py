# /// script
# requires-python = ">=3.11"
# dependencies = [
#     "httpx>=0.28,<0.29",
#     "mcp>=1,<2",
#     "pydantic>=2.11,<3",
#     "pyyaml>=6,<7",
# ]
# ///
"""Expose the local Playwright-assisted workflow over MCP stdio."""

from typing import Any

from mcp.server.fastmcp import FastMCP
from runner import Run
from schema import RunContext

mcp = FastMCP("Local Playwright UI Tool")


@mcp.tool()
async def run_ui_check(request: RunContext) -> dict[str, Any]:
    """Test or debug a trusted local application with Playwright and local MLX.

    Supply a loopback app URL, goal, verification criteria with stable IDs, and
    reproduction steps. Include known selectors, fixture values and expected console or
    network signals as context. Optional typed steps execute before exploratory analysis.
    Returns the browser-backed report and local artifact paths for the main agent.
    """
    return await Run(request).execute()


if __name__ == "__main__":
    mcp.run(transport="stdio")
