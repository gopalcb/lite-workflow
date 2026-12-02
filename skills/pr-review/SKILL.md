---
name: pr-review
description: Performs a structured, high-signal pull request code review evaluating logic, security, performance, architecture, and test coverage. Use whenever the user asks to review a PR, inspect a git diff, audit code changes before merging, or check a branch against main.
---

# Pull Request Review Skill

Execute a thorough, constructive, and actionable code review on the provided pull request, git diff, or changed files.

## Execution Workflow

1. **Gather Context:**
   - Read the PR title, description, or linked issue to understand the intended behavior.
   - Inspect the full diff (`git diff` or changed files) to see both additions and surrounding context.
   - Identify the programming languages, frameworks, and architectural patterns used in the repository.

2. **Evaluate Across Five Core Dimensions:**
   - **Correctness & Edge Cases:** Verify business logic, null/empty handling, boundary conditions, concurrency/race conditions, and explicit error handling.
   - **Security & Privacy:** Check for injection risks, missing auth/permission guards, hardcoded secrets, and accidental logging of PII or tokens.
   - **Architecture & Maintainability:** Check separation of concerns, readability, naming clarity, and avoidance of over-engineering or duplicate logic.
   - **Performance & Resources:** Look for N+1 queries, unbounded loops/datasets, blocking operations, and unclosed resources (listeners, connections, timers).
   - **Testing & Observability:** Confirm new behavior and failure modes have deterministic tests, and critical paths include useful logging/metrics.

3. **Filter & Prioritize Findings:**
   - Ignore trivial formatting or subjective style preferences already handled by linters/formatters.
   - Assign exactly one severity tag to every comment:
     - `[BLOCKER]` — Bugs, security flaws, data loss risks, or breaking changes that must be fixed before merge.
     - `[SUGGESTION]` — Concrete improvements for performance, readability, or maintainability.
     - `[QUESTION]` — Ambiguities in intent, business rules, or edge-case expectations.
     - `[NIT]` — Minor, non-blocking polish (typos, small naming tweaks).

4. **Draft Actionable Feedback:**
   - Critique the code objectively; never critique the author.
   - Explain *why* an issue matters and include a `diff` block showing the exact fix whenever possible.

---

## Output Template

Always format the final review strictly using this structure:

````markdown
### PR Review Summary
<2–3 sentences summarizing what the PR changes and overall readiness.>

### Findings

#### `<path/to/file.ext>`
- **Line <number> — [SEVERITY]:** <Clear explanation of the issue and its impact.>
  ```diff
  - <original code>
  + <suggested fix>
  ```

*(If no issues are found, state: "No blocking issues or major concerns found.")*

### Positive Highlights
- <Call out 1–2 examples of clean design, strong edge-case handling, or thorough tests.>

### Verdict
**[APPROVE | REQUEST CHANGES | COMMENT]** — <One-sentence justification based on the highest-severity finding.>
````
