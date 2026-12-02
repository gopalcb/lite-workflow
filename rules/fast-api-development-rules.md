# FastAPI Development Best Practices

## 1. Configuration & Lifespan Management
- Environment Settings: Use `pydantic-settings` (`BaseSettings`) in `app/core/config.py` to validate environment variables at startup rather than calling `os.getenv()` across modules.
- Lifespan Events: Use `@asynccontextmanager` with `lifespan` on the `FastAPI` instance instead of deprecated `@app.on_event("startup")` hooks to manage DB pools and HTTP clients:
  ```python
  # app/core/config.py
  from pydantic_settings import BaseSettings


  class Settings(BaseSettings):
      database_url: str
      secret_key: str
      debug: bool = False

      model_config = {"env_file": ".env"}


  settings = Settings()


  # app/main.py
  from contextlib import asynccontextmanager
  from fastapi import FastAPI


  @asynccontextmanager
  async def lifespan(app: FastAPI):
      # Initialize DB connections / clients here
      yield
      # Clean up connections on shutdown


  app = FastAPI(lifespan=lifespan)
  ```

## 2. Strict Pydantic Schemas & Validation
- Separate Input, Update, and Output Models: Never expose database ORM models directly or reuse input models containing sensitive fields (like `hashed_password`) in responses.
- Field Validation: Enforce constraints (`Field`, `EmailStr`, `ConfigDict(from_attributes=True)`) inside schemas rather than manual `if` checks in routes:
  ```python
  from pydantic import BaseModel, ConfigDict, EmailStr, Field


  class UserCreate(BaseModel):
      email: EmailStr
      password: str = Field(min_length=8, max_length=128)


  class UserUpdate(BaseModel):
      email: EmailStr | None = None
      is_active: bool | None = None


  class UserResponse(BaseModel):
      id: int
      email: EmailStr
      is_active: bool

      model_config = ConfigDict(from_attributes=True)
  ```

## 3. Dependency Injection & Reusable Dependencies
- Use `Annotated` with `Depends(...)` in `app/api/deps.py` for database sessions, authentication, and pagination so dependencies stay clean, typed, and easy to override in tests:
  ```python
  from collections.abc import Generator
  from typing import Annotated
  from fastapi import Depends, HTTPException, status
  from sqlalchemy.orm import Session

  from app.db.session import SessionLocal
  from app.models.user import User


  def get_db() -> Generator[Session, None, None]:
      db = SessionLocal()
      try:
          yield db
      finally:
          db.close()


  DbSession = Annotated[Session, Depends(get_db)]


  def get_current_user() -> User:
      # Add credential verification and user lookup before enabling access.
      raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")


  CurrentUser = Annotated[User, Depends(get_current_user)]
  ```

## 4. Async vs. Sync Execution Rules
- Never Block the Event Loop: Use `async def` only when all I/O inside the endpoint uses non-blocking `await` calls (e.g., `httpx.AsyncClient`, async SQLAlchemy).
- Sync I/O & CPU Work: Use standard `def` for synchronous database drivers (standard SQLAlchemy) or blocking libraries (`requests`, file processing) so FastAPI automatically runs them in an external threadpool:
  ```python
  # Good: standard `def` for synchronous DB calls
  @router.get("/{user_id}", response_model=UserResponse)
  def read_user(user_id: int, db: DbSession) -> UserResponse:
      return user_service.get_user_or_404(db, user_id)


  # Good: `async def` when awaiting async clients
  @router.get("/{user_id}/external")
  async def fetch_external_profile(user_id: int) -> dict:
      async with httpx.AsyncClient() as client:
          res = await client.get(f"https://example.com/profiles/{user_id}")
          res.raise_for_status()
          return res.json()
  ```

## 5. Service Layer & Domain Error Handling
- Keep Routes Thin: Route handlers in `app/api/routes/` only handle HTTP status codes, dependencies, and response serialization. Keep business logic and queries in `app/services/`.
- Custom Domain Exceptions: Raise domain-specific exceptions in `app/services/` and map them to HTTP responses via global exception handlers in `app/main.py` instead of coupling services to `fastapi.HTTPException`:
  ```python
  # app/core/exceptions.py
  class EntityNotFoundError(Exception):
      def __init__(self, entity: str, entity_id: int) -> None:
          self.message = f"{entity} with id {entity_id} not found"
          super().__init__(self.message)


  # app/main.py
  from fastapi import Request, status
  from fastapi.responses import JSONResponse
  from app.core.exceptions import EntityNotFoundError


  @app.exception_handler(EntityNotFoundError)
  async def not_found_handler(request: Request, exc: EntityNotFoundError) -> JSONResponse:
      return JSONResponse(status_code=status.HTTP_404_NOT_FOUND, content={"detail": exc.message})
  ```

## 6. Background Tasks & Testing
- Background Tasks: Use FastAPI `BackgroundTasks` only for lightweight post-response actions (e.g., sending an email). Use a task queue (Celery/ARQ) for heavy or retryable jobs.
- Testing with Dependency Overrides: Write endpoint tests in `tests/` using `TestClient` (or `httpx.AsyncClient`) and `app.dependency_overrides` to swap out the database or auth dependencies:
  ```python
  from fastapi.testclient import TestClient
  from app.main import app
  from app.api.deps import get_db

  def test_create_user(test_db, monkeypatch):
      monkeypatch.setitem(app.dependency_overrides, get_db, lambda: test_db)
      with TestClient(app) as client:
          response = client.post(
              "/users/",
              json={"email": "dev@example.com", "password": "strongpassword"},
          )
      assert response.status_code == 201
  ```
