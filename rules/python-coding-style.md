# Python Coding Style & Rules

## Python project structure
- Follow the existing project and framework layout. For a new app without a framework convention, put app code under `app/` and name service files like `user_service.py`.
- Put tests in `tests/`. Extend an existing test when it covers the same behavior.
- Keep shared settings in the project's existing configuration module. Keep values used in one place close to their use.

## General Standards
- Formatting & Linting: Follow PEP 8 conventions. Keep lines concise and remove unused imports or dead code.
- Naming Conventions:
  - `snake_case` for functions, variables, and module filenames (e.g., `user_service.py`)
  - `PascalCase` for classes and Pydantic/dataclass models (e.g., `UserProfile`)
  - `UPPER_SNAKE_CASE` for constants (e.g., `MAX_RETRIES = 3`)
- Imports: Group imports cleanly in standard order (standard library, third-party packages, local modules) and prefer absolute imports:
  ```python
    import logging
    from pathlib import Path

    from pydantic import BaseModel

    from app.services.auth_service import verify_token
  ```

- Type Hints: Add explicit type annotations to all function parameters, return types, and class attributes:
  ```python
    def get_user_email(user_id: int, active_only: bool = True) -> str:
      ...
  ```

- Prefer four or fewer parameters where practical. Group related fields in a named type when it makes the interface easier to read.
- Keep collection types specific, such as `list[UserProfile]`. Use a named type for complex structures and wrap long signatures using the project's formatter.

- Data Structures: Prefer `dataclasses` or Pydantic models over unstructured dictionaries when passing domain data between modules:
  ```python
  from dataclasses import dataclass

  @dataclass(frozen=True)
  class UserProfile:
      id: int
      email: str
      is_active: bool = True
  ```

## Comments and logging

- Use docstrings for module purpose or function behavior when the code needs that context. Use comments for decisions and logic that need explanation.
- Follow the project's logging setup. When daily file logs are used, use `logs/log__yyyy-mm-dd.log`. Keep secrets and request bodies out of logs.

## Avoid unnecessary complexity

- Validate types at the boundary that receives the data and reuse shared validation.
- Extract complex conditions into named values and use loops when nested comprehensions become hard to read.
- Handle exceptions where the caller can recover or report the error with useful context.
