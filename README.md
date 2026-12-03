# Lite Workflow

From a project’s root directory, run `codex-init`. Each run clones the default branch of Lite Workflow from GitHub into a temporary directory. The installer maps the templates into the project and removes the temporary clone when it finishes.

In the workflow checkout, `skills/`, `state.json`, `config.toml`, `agents/`, `custom-tools/`, `hooks/`, `hooks.json`, and `rules/` are at the repository root. In the target project, the initializer puts skills and state under `.agents/` and the Codex config, custom agents, tools, hooks, and rules under `.codex/`. Shared instructions and documentation come from `scaffold/`.

A new project gets an empty `.agents/state.json`. The only docs templates are the task list and work-history index. Repeat installs preserve project state and any existing copies of excluded docs. [Workflow references](scaffold/docs/index.md)

If an existing template file differs, the command lists it and waits for a choice. Choose **yes** to overwrite the listed files, **skip** to install missing files and add the shared Git ignore rules, or press **Enter** to cancel.

Frontend and Angular guidance now uses the `frontend-development` skill and `.codex/rules/frontend-development-rules.md`. After updating an existing project, review the old `.agents/skills/angular-development/`, `.codex/rules/frontend-design-rules.md`, and `.codex/rules/angular-development-style.md` for local edits before removing them.

The command requires Python 3.9 or newer, Git, and authenticated GitHub access. To run it without the `~/bin/codex-init` link, invoke the executable by its full path from the project root.

## Git ignore rules

`codex-init` creates a root `.gitignore` or adds any missing entries from the [scaffold defaults](scaffold/gitignore) to the existing file. It preserves existing rules. The defaults exclude `/.agents/`, `/.codex/`, `/docs/`, `/project-theme/`, and `/project-theme-indexing.md`. Add implementation-specific rules in the target project's root ignore file. Previously tracked paths require a separate Git commit to remove them from tracking. [Agent system files map](scaffold/docs/agent-system-files-map.md#git-ignore-rules)

## Project theme setup

For zsh, the installer copies the startup hook from GitHub into `~/.config/lite-workflow/` (or `$XDG_CONFIG_HOME/lite-workflow/`) and registers it in `.zshrc`. The hook runs the theme picker from the target project. The picker can also open through the native project hook or during the first UI build. [Custom tool calling rules](rules/custom-tool-calling-rules.md#frontend-theme-selector) · [Codex hook trust](https://learn.chatgpt.com/docs/hooks)

The annotated tag `december-2026` identifies the December 2026 workflow snapshot.
