"""Validate browser selections and hold the finalized MCP result."""

from dataclasses import dataclass, field
from secrets import token_urlsafe
from threading import Event, Lock
from typing import TypedDict

from app.services.themes import Theme


MAX_SELECTIONS = 100
NOTE_LIMIT = 2000


class ElementNote(TypedDict):
    component: str
    selector: str
    label: str
    usage_instruction: str


class Selection(TypedDict):
    theme: dict[str, str]
    elements: list[ElementNote]
    other_instruction: str
    saved_as_default: bool


def clean_text(value: object, limit: int = NOTE_LIMIT) -> str:
    if not isinstance(value, str) or len(value) > limit:
        raise ValueError(f"Each text value must be at most {limit} characters.")
    return value.strip()


def parse_selection(payload: object, theme: Theme) -> Selection:
    if not isinstance(payload, dict):
        raise ValueError("The submission is missing.")
    elements = payload.get("elements")
    set_default = payload.get("set_default")
    if not isinstance(set_default, bool):
        raise ValueError("Choose whether to save the theme as default.")
    if not isinstance(elements, list) or len(elements) > MAX_SELECTIONS:
        raise ValueError(f"Select up to {MAX_SELECTIONS} elements.")

    notes: list[ElementNote] = []
    selectors: set[str] = set()
    for element in elements:
        if not isinstance(element, dict):
            raise ValueError("An element selection is invalid.")
        selector = clean_text(element.get("selector"), 1000)
        component = clean_text(element.get("component"), 200)
        if not selector or not component or selector in selectors:
            raise ValueError("Each selected element must have a unique reference.")
        selectors.add(selector)
        notes.append({
            "component": component,
            "selector": selector,
            "label": clean_text(element.get("label"), 200),
            "usage_instruction": clean_text(element.get("usage_instruction")),
        })

    return {
        "theme": theme.reference(),
        "elements": notes,
        "other_instruction": clean_text(payload.get("other_instruction")),
        "saved_as_default": set_default,
    }


@dataclass
class SelectionSession:
    token: str = field(default_factory=lambda: token_urlsafe(24))
    ready: Event = field(default_factory=Event)
    lock: Lock = field(default_factory=Lock)
    result: Selection | None = None
    call_id: str = ""
    active_id: str | None = None
    finalized_id: str | None = None
