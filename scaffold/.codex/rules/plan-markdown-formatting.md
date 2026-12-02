# Plan Markdown formatting

- Use one status from `pending-review`, `pending-implementation`, `in-progress` and `done`.
- Use `planner` as the default agent and record `turn-session` when the session ID is available.
- Record `created-at` in UTC as `yyyy-mm-dd__hh:mm`. Add a clarification section when answers affect the plan.
- Use `- [ ]` for each TODO and change it to `- [x]` when complete.

```markdown
---
status: pending-review
agent: planner
created-at: 2026-12-01__14:00
---

# Plan title

## Task summary

Describe the requested behavior and implementation approach.

## Acceptance criteria

- State the behavior to verify.

## TODO tracker

- [ ] Implement the requested behavior.
- [ ] Verify the acceptance criteria.
```
