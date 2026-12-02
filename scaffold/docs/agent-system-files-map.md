# Agent system files map

| Location | When to use it |
| --- | --- |
| [AGENTS.md](../AGENTS.md) | Read for scope, planning, clarification and work history instructions. |
| [Project configuration](../../config.toml) | Configure Codex and its MCP connections. |
| [Skills](../../skills/) | Find the skill relevant to the task. |
| [Rule files](../../rules/) | Find planning and development rules. |
| [PR reviewer](../../agents/pr-reviewer.toml) | Find the GitHub review agent. |
| [Custom MCP tools](../../custom-tools/) | Find the local tool scripts. |

## Git ignore rules

`codex-init` merges the [shared ignores](../gitignore) into the project's root `.gitignore`.

```gitignore
/.agents/
/.codex/
/docs/
/project-theme/
/project-theme-indexing.md
```

Add application-specific rules to the project's root `.gitignore`. Git applies these rules to untracked files. If a path is already tracked, use `git rm --cached` with `-r` for directories and commit the removal to keep the working copy while removing the path from subsequent commits. Earlier commits retain their contents.
