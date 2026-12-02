# Security findings

## Markdown writer validates workspace containment before writing

The earlier version resolved the destination and wrote the file before checking containment. The writer now rejects destinations outside the workspace immediately after resolving the target, before it creates directories or writes files.

## Backend rule examples

The Flask example now requires a configured signing key and strips submitted input from validation errors. The FastAPI authentication example denies access until credential verification and user lookup are implemented.

## Frontend theme selector

The picker binds to `127.0.0.1:2026`, validates the request host, and uses a random session URL for its gallery, previews, draft submissions, and finalization. Draft submission and finalization validate JSON and reject requests with a foreign browser origin. Theme assets are resolved within the selected catalogue directory.

Catalogue HTML and inline scripts run in the picker's browser origin. Configure `FRONTEND_THEME_LIBRARY` only with trusted local theme bundles.

## Local workspace tool data

The ignored `.codex/custom-tools/tool-calling-data/` directory stores JSON call logs for the three workspace tools and SQLite theme selection history. The data can include clarification questions and answers, submitted Markdown, theme instructions, workspace paths, and associated call and selection IDs. Theme selection history is available in the local picker during an active session.
