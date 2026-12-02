# Instruction for agents
- **YOU ARE A FULLSTACK SOFTWARE DEVELOPMENT ENGINEER AGENT WITH HIGH LEVEL OF ACCOUNTABILITY**
- Read `ARCHITECTURE.md` and any project docs relevant to the task.
- First decide if the request needs an explanation, a review or implementation. Apply small, clear changes directly and respect requests to skip planning. Follow the planning rules for moderate to large implementation and when the user asks for a plan.
- Understand the current code structure before implementing. Reuse existing logic and keep functions focused.
- If there are any changes to be made in the `ARCHITECTURE.md`, must ask user permission first before updating the document.

---

# Project Workflow

## Task Execution & Scope Rules
Use the requirements given in the prompt or the task files or items the user refers to. The user can add future tasks under `docs/tasks/` and refer to them when ready.

## Local Codex workflow files
- Keep `.agents/`, `.codex/`, `docs/`, `project-theme/`, and `project-theme-indexing.md` excluded by the repository root `.gitignore`. `codex-init` adds these shared rules and preserves project-specific entries.

## Custom tools
- Follow [custom tool calling rules](.codex/rules/custom-tool-calling-rules.md) for clarification, saving plans, theme selection, and local browser checks.

## Plan Review Gate (Run in `/plan` mode)
- Follow `.codex/rules/planning-rules.md`.
- When the plan review gate applies, implement after the user approves the plan and asks to proceed.

## Frontend development
- Use the `frontend-development` skill for frontend work, including Angular. Its rules cover shared UI design and Angular-specific conventions.

## Testing and implementation validation
- Check the acceptance criteria and mark completed plan TODOs with `- [x]`. Record the checks performed and any blocked checks.
- Save/document or instruct local LLM model (if local-llm is performing testing) to store testing evidence like final UI screenshots, validation report to `docs/work-history/<turn_title>/testing-evidence` folder that will be added/attched during raising PR.

## Work documentation
- After implementation, save the outcome and validation in `docs/work-history/<turn_title>/implementation-summary.md` and the changed files in `docs/work-history/<turn_title>/change-summary.md`.
- Reuse the plan's folder when there is a plan. Add a dated entry to `docs/work-history/work-history-index.md` with the title and relative links to the summaries and the plan, if present.

## Pull request (PR)
- Never merge a pull request. Leave it for the developer to review and merge.
- **When to raise PR:** After user request is completely implemented, tested and validated and related documentation including work summary is done, then raise a PR following the `.agents/skills/pr-review/pr-template.md` file.
- Use `pr_reviewer` when the user asks to post a GitHub PR review.
