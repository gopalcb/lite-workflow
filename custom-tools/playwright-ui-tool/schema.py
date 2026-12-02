"""The main agent's run input, browser action schema, and local configuration."""

from pathlib import Path
from typing import Annotated, Any, Literal
from urllib.parse import urlsplit

import yaml
from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

ROOT = Path(__file__).resolve().parent
ShortText = Annotated[str, StringConstraints(min_length=1, max_length=350)]
ContextText = Annotated[str, StringConstraints(min_length=1, max_length=2400)]
SmallNumber = Annotated[int, Field(ge=-10000, le=10000)]
Action = Literal[
    "navigate",
    "back",
    "forward",
    "reload",
    "tabs",
    "tab_select",
    "tab_close",
    "click",
    "double_click",
    "hover",
    "fill",
    "type",
    "press",
    "focus",
    "blur",
    "check",
    "uncheck",
    "select",
    "drag",
    "scroll",
    "wheel",
    "mouse_move",
    "dialog",
    "viewport",
    "motion",
    "snapshot",
    "inspect",
    "animation",
    "mutations",
    "diagnostics",
    "screenshot",
    "assert",
    "wait",
]
CheckKind = Literal[
    "visible",
    "hidden",
    "enabled",
    "disabled",
    "focused",
    "checked",
    "text",
    "contains_text",
    "value",
    "attribute",
    "css",
    "count",
    "url",
    "console",
    "request",
    "request_failed",
    "page_error",
    "animation_event",
    "mutation",
]


def local_origin(url: str, *, literal_ip: bool = False) -> str:
    if any(
        character.isspace() or ord(character) < 32 or character in "\\\x7f"
        for character in url
    ):
        raise ValueError(
            "Use an absolute HTTP(S) URL without whitespace or backslashes."
        )
    parts = urlsplit(url)
    allowed = {"127.0.0.1", "::1"}
    if not literal_ip:
        allowed.add("localhost")
    if (
        parts.scheme not in {"http", "https"}
        or parts.hostname not in allowed
        or parts.username is not None
        or parts.password is not None
    ):
        raise ValueError("Use a loopback HTTP(S) URL without embedded credentials.")
    host = "[::1]" if parts.hostname == "::1" else parts.hostname
    default_port = 80 if parts.scheme == "http" else 443
    port = parts.port
    if port == 0:
        raise ValueError("Use a nonzero port.")
    suffix = f":{port}" if port is not None and port != default_port else ""
    return f"{parts.scheme}://{host}{suffix}"


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, allow_inf_nan=False)


class Viewport(Input):
    width: int = Field(default=1280, ge=240, le=3840)
    height: int = Field(default=800, ge=240, le=2160)


class Target(Input):
    css: ShortText | None = None
    role: ShortText | None = None
    name: ShortText | None = None
    test_id: ShortText | None = None
    text: ShortText | None = None
    frame: ShortText | None = None
    nth: int | None = Field(default=None, ge=0, le=1000)
    exact: bool = True

    @model_validator(mode="after")
    def single_locator(self) -> "Target":
        if (
            sum(
                item is not None
                for item in (self.css, self.role, self.test_id, self.text)
            )
            != 1
        ):
            raise ValueError(
                "Give exactly one target locator: css, role, test_id, or text."
            )
        if self.name is not None and self.role is None:
            raise ValueError("Target name requires role.")
        return self


class BrowserStep(Input):
    action: Action
    target: Target | None = None
    destination: Target | None = None
    value: Annotated[str, StringConstraints(max_length=1200)] | None = None
    name: ShortText | None = None
    kind: CheckKind | None = None
    check_id: ShortText | None = None
    x: SmallNumber | None = None
    y: SmallNumber | None = None
    index: int | None = Field(default=None, ge=0, le=100)
    ms: int | None = Field(default=None, ge=0, le=10000)
    status: int | None = Field(default=None, ge=100, le=599)
    viewport: Viewport | None = None
    properties: list[ShortText] = Field(default_factory=list, max_length=15)
    full_page: bool = False
    opens_tab: bool = False


class Criterion(Input):
    id: Annotated[str, StringConstraints(pattern=r"^[A-Za-z0-9_-]{1,32}$")]
    expected: ContextText


class RunContext(Input):
    url: Annotated[str, StringConstraints(min_length=1, max_length=1500)]
    goal: ContextText
    mode: Literal["testing", "debugging"] = "testing"
    criteria: list[Criterion] = Field(default_factory=list, max_length=12)
    reproduction_steps: list[ContextText] = Field(default_factory=list, max_length=12)
    context: ContextText | None = None
    viewport: Viewport = Field(default_factory=Viewport)
    allowed_origins: list[ShortText] = Field(default_factory=list, max_length=8)
    steps: list[BrowserStep] = Field(default_factory=list, max_length=40)

    @model_validator(mode="after")
    def validate_context(self) -> "RunContext":
        if not self.goal.strip():
            raise ValueError("Describe the UI task in goal.")
        local_origin(self.url)
        if len({criterion.id for criterion in self.criteria}) != len(self.criteria):
            raise ValueError("Criterion IDs must be unique.")
        for origin in self.allowed_origins:
            parts = urlsplit(origin)
            if parts.path not in {"", "/"} or parts.query or parts.fragment:
                raise ValueError(
                    "allowed_origins entries must contain only the origin."
                )
            local_origin(origin)
        return self


class ModelConfig(Input):
    id: ShortText
    base_url: ShortText
    chat_template_kwargs: dict[str, Any] = Field(default_factory=dict)
    max_tokens: int = Field(ge=128, le=8192)
    timeout_seconds: int = Field(ge=5, le=240)

    @model_validator(mode="after")
    def validate_url(self) -> "ModelConfig":
        local_origin(self.base_url, literal_ip=True)
        parts = urlsplit(self.base_url)
        if parts.path.rstrip("/") != "/v1" or parts.query or parts.fragment:
            raise ValueError("The local model base URL must end in /v1.")
        return self


class BrowserConfig(Input):
    action_timeout_ms: int = Field(ge=500, le=20000)
    headless: bool


class RunConfig(Input):
    max_model_turns: int = Field(ge=1, le=40)
    timeout_seconds: int = Field(ge=10, le=580)


class Config(Input):
    model: ModelConfig
    browser: BrowserConfig
    run: RunConfig


def load_config() -> Config:
    return Config.model_validate(yaml.safe_load((ROOT / "config.yaml").read_text()))
