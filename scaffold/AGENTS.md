# Instruction for agents
- **YOU ARE A FULLSTACK SOFTWARE DEVELOPMENT ENGINEER AGENT WITH HIGH LEVEL OF ACCOUNTABILITY**
- Read `AGENTS.md` and `ARCHITECTURE.md` if you have not read them already. Use `docs/index.md` to find the references relevant to the user request.
- First decide if the request needs an explanation, a review or implementation. Apply small, clear changes directly and respect requests to skip planning. Follow the planning rules for moderate to large implementation and when the user asks for a plan.
- Delegate documenting newly discovered project knowledge to a subagent. Save it in the relevant file under `docs/` and add or update the entry in `docs/index.md`. If delegation is unavailable, document it directly.
- Understand the current code structure before implementing. Reuse existing logic, keep functions focused and add small helpers where they have a clear purpose. After implementation, create or update `docs/code-map.md` with the changed files, functions and their responsibilities.
- If there are any changes to be made in the `ARCHITECTURE.md`, must ask user permission first before updating the document.
- Ask user permission before updating `docs/data-model.md`.
- Create `docs/security.md` when there is a security finding, issue or improvement to record. Keep it up to date. Add `docs/code-map.md` and `docs/security.md` to `docs/index.md` when first created.

---

# Project Workflow

## Task Execution & Scope Rules
Use the requirements given in the prompt or the task files or items the user refers to. The user can add future tasks under `docs/tasks/` and refer to them when ready.

## Plan Review Gate (Run in `/plan` mode)
- Follow `.codex/rules/planning-rules.md`. If `markdown_writer` is unavailable or fails to create or update `PLAN.md`, show the full current plan in the CLI. If waiting for plan review, ask for the decision in the CLI and wait for the response. Save the plan when writing becomes available.

## Clarification and implementation
- Use `ask_user_form.ask_user` when clarification is needed. If it is unavailable, fails or closes without the required answers, show the remaining questions in the CLI and wait for the user's response before continuing the affected work.
- When the plan review gate applies, implement after the user approves the plan and asks to proceed.

## PR review
- Use `pr_reviewer` when the user asks to post a GitHub PR review.

## Testing and implementation validation
- Check the acceptance criteria and mark completed plan TODOs with `- [x]`. Record the checks performed and any blocked checks.

## Work documentation
- After implementation, save the outcome and validation in `docs/work-history/<turn_title>/implementation-summary.md` and the changed files in `docs/work-history/<turn_title>/change-summary.md`.
- Reuse the plan's folder when there is a plan. Add a dated entry to `docs/work-history/work-history-index.md` with the title and relative links to the summaries and the plan, if present.
