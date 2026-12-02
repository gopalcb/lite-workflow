# TypeScript coding style

- Follow the project's TypeScript, formatter and lint settings. Reuse existing types and utilities.
- Use strict typing for new code. Use `unknown` for untrusted values and narrow them before use.
- Use named types for shared data, distinguish optional and nullable values, and type exported function signatures.
- Handle async errors where the caller can recover or show feedback.
