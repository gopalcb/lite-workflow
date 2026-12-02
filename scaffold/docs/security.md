# Security findings

## Markdown writer validates repository containment after writing

Source review of `markdown_writer.write_markdown` found that it resolves the destination, creates directories, and writes the file before `relative_to(repo_root)` checks repository containment. A destination outside the repository could therefore be modified before the tool returns an error, subject to the server process's permissions.

Check containment immediately after resolving the target and before creating directories or writing the file. The smoke test used only a temporary path within the repository.

## Backend rule examples

The Flask example now requires a configured signing key and strips submitted input from validation errors. The FastAPI authentication example denies access until credential verification and user lookup are implemented.
