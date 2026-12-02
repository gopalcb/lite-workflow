# Planning rules

1. Resolve any required clarification using the [custom tool calling rules](custom-tool-calling-rules.md#clarification-form).
2. Outline the implementation, edge cases and acceptance criteria. Follow `ARCHITECTURE.md` and consult the existing schemas for data changes. For UI work, describe the user flow, integration and failure states.
3. Save the plan at `docs/work-history/<turn_title>/PLAN.md` with status `pending-review`. Follow `.codex/rules/plan-markdown-formatting.md` and the [Markdown writer rules](custom-tool-calling-rules.md#markdown-writer). Use a unique lowercase, hyphenated title and reuse the folder for revisions and implementation.
4. Show the saved plan link and ask for a review decision. Use `request_user_input` when available and otherwise ask in the CLI and wait. If saving fails, follow the Markdown writer fallback.
   - **Approve and implement** — Move to implementation mode, set `in-progress` and implement.
   - **Approve for later** — Set `pending-implementation` and stop.
   - **Request changes** — Update the plan from the feedback, set `pending-review` and ask for review again.
5. During implementation, check off completed TODOs. Set `done` after verifying the acceptance criteria and record the results in work history.
