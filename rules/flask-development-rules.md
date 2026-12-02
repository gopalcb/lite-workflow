# Flask Development Best Practices

## 1. Application Factory Pattern & Directory Layout
- App Factory: Always instantiate the Flask app inside a `create_app()` factory function rather than at module import time so multiple instances (dev, testing, prod) can be created cleanly without circular imports.
- Directory Layout: Keep route modules, extensions, schemas, services, and models separated into dedicated folders:
  ```text
  app/
  ├── __init__.py          # create_app() factory & route registration
  ├── config.py            # Environment-specific Config classes
  ├── extensions.py        # Unbound extension instances (db, migrate, jwt)
  ├── api/
  │   └── users.py               # User route handlers
  ├── schemas/
  │   └── user.py          # Request/response validation (Pydantic or Marshmallow)
  ├── services/
  │   └── user_service.py  # Business logic & DB queries
  └── models/
      └── user.py          # SQLAlchemy models
  ```
- Example Factory & Extensions Setup:
  ```python
  # app/extensions.py
  from flask_sqlalchemy import SQLAlchemy
  from flask_migrate import Migrate

  db = SQLAlchemy()
  migrate = Migrate()


  # app/__init__.py
  from flask import Flask
  from app.config import Config
  from app.extensions import db, migrate


  def create_app(config_class: type[Config] = Config) -> Flask:
      app = Flask(__name__)
      app.config.from_object(config_class)
      if not app.config["SECRET_KEY"]:
          raise RuntimeError("SECRET_KEY must be configured")

      db.init_app(app)
      migrate.init_app(app, db)

      from app.api.users import register_user_routes
      register_user_routes(app)

      return app
  ```

## 2. Modular Route Registration (Without Blueprints)
- Group related endpoints inside `register_<feature>_routes(app: Flask)` functions in `app/api/` and attach them directly to `app` inside `create_app()`.
- Keep route handlers thin: parse requests, validate input, call `app/services/`, and return explicit JSON responses with HTTP status codes:
  ```python
  # app/api/users.py
  from flask import Flask, jsonify, request
  from pydantic import ValidationError

  from app.schemas.user import UserCreate, UserResponse
  from app.services import user_service


  def register_user_routes(app: Flask) -> None:
      @app.post("/api/users/")
      def create_user():
          try:
              payload = request.get_json(silent=True) or {}
              payload = UserCreate.model_validate(payload)

          except ValidationError as exc:
              details = [
                  {"field": error["loc"], "type": error["type"]}
                  for error in exc.errors(include_input=False)
              ]
              return jsonify({"detail": details}), 400

          user = user_service.create_user(payload)
          user = UserResponse.model_validate(user).model_dump()
          return jsonify(user), 201
  ```

## 3. Configuration & Secrets Management
- Define configuration classes in `app/config.py`. Start with the local development configuration and add test configuration when needed.
- Read `SECRET_KEY` and `DATABASE_URL` from the environment. Require a configured key when signing is used and use a separate key in tests.
  ```python
  # app/config.py
  import os
  from secrets import token_hex


  class Config:
      SECRET_KEY = os.environ.get("SECRET_KEY")
      SQLALCHEMY_DATABASE_URI = os.environ.get("DATABASE_URL")
      SQLALCHEMY_TRACK_MODIFICATIONS = False


  class TestingConfig(Config):
      TESTING = True
      SECRET_KEY = token_hex(32)
      SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
  ```

## 4. Request Context & Global Error Handling
- Context Safety: Never access `request`, `g`, or `current_app` inside background threads or module-level code outside an active request/application context. Pass explicit data values into `app/services/` instead of passing Flask's `request` object.
- Centralized Error Handlers: Register `@app.errorhandler(...)` hooks in `create_app()` so all errors return consistent JSON payloads instead of HTML error pages:
  ```python
  # app/errors.py
  from flask import Flask, jsonify
  from werkzeug.exceptions import HTTPException


  class DomainError(Exception):
      def __init__(self, message: str, status_code: int = 400) -> None:
          self.message = message
          self.status_code = status_code
          super().__init__(message)


  def register_error_handlers(app: Flask) -> None:
      @app.errorhandler(DomainError)
      def handle_domain_error(exc: DomainError):
          return jsonify({"detail": exc.message}), exc.status_code

      @app.errorhandler(HTTPException)
      def handle_http_exception(exc: HTTPException):
          return jsonify({"detail": exc.description}), exc.code or 500
  ```

## 5. Database Sessions & Testing
- Transaction Hygiene: Keep `db.session.commit()` inside the service layer (or a single unit-of-work boundary) and call `db.session.rollback()` on exceptions.
- Pytest Fixture Setup: Use `create_app(TestingConfig)` and `app.test_client()` in `tests/conftest.py` so every test runs in isolation:
  ```python
  # tests/conftest.py
  import pytest
  from app import create_app
  from app.config import TestingConfig
  from app.extensions import db


  @pytest.fixture()
  def client():
      app = create_app(TestingConfig)
      with app.app_context():
          db.create_all()
          try:
              yield app.test_client()
          finally:
              db.session.remove()
              db.drop_all()
  ```
