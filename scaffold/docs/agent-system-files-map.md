# Agent system files map

| Location | When to use it |
| --- | --- |
| [AGENTS.md](../AGENTS.md) | Read for scope, planning, clarification and work history instructions. |
| [Project configuration](../.codex/config.toml) | Configure Codex and its MCP connections. |
| [Skills](../.agents/skills/) | Load the skill relevant to the task. |
| [Rule files](../.codex/rules/) | Read the planning or development rules referenced by a skill. |
| [PR reviewer](../.codex/agents/pr-reviewer.toml) | Post a requested review through GitHub MCP, then save the summary. |
| [Custom MCP tools](../.codex/custom-tools/) | Use the Markdown writer, clarification form, and [frontend theme selector](frontend-theme-selector.md). See the [uv setup and smoke test](custom-mcp-smoke-test.md). |

For posted PR reviews, use an authenticated GitHub MCP connection with PR write access in the parent session. If it has no connection, use the example in [project configuration](../.codex/config.toml) with a token supplied through the environment. [GitHub MCP setup](https://docs.github.com/en/copilot/how-tos/copilot-in-your-ide/customize-copilot/extend-copilot-with-tools-and-context/set-up-the-github-mcp-server)
