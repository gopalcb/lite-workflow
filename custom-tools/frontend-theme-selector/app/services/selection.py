"""Track selection, indexing progress, and the MCP result for one picker."""

from dataclasses import dataclass, field
from datetime import datetime
from secrets import token_urlsafe
from threading import Lock
from time import monotonic
from typing import NotRequired, TypedDict

from app.services.themes import Theme


class Selection(TypedDict):
    theme: dict[str, str]
    elements: list[dict[str, str]]
    other_instruction: str
    saved_as_default: bool


class IndexingEvent(TypedDict):
    time: str
    message: str


class SelectionStatus(TypedDict):
    status: str
    completed: NotRequired[int]
    total: NotRequired[int]
    current: NotRequired[str]
    model_name: NotRequired[str]
    logs: NotRequired[list[IndexingEvent]]
    error: NotRequired[str]
    tool_call_id: NotRequired[str]
    selection_record_id: NotRequired[str]
    selection: NotRequired[Selection | None]


@dataclass
class SelectionSession:
    call_id: str
    token: str = field(default_factory=lambda: token_urlsafe(24))
    lock: Lock = field(default_factory=Lock)
    theme: Theme | None = None
    status: str = "pending"
    completed: int = 0
    current: str = ""
    model_name: str = ""
    logs: list[IndexingEvent] = field(default_factory=list)
    error: str = ""
    closing: bool = False
    result: Selection | None = None
    finalized_id: str = ""
    updated_at: float = field(default_factory=monotonic)

    def snapshot(self, total: int, include_logs: bool = False) -> SelectionStatus:
        with self.lock:
            state: SelectionStatus = {
                "status": self.status, "completed": self.completed, "total": total,
                "current": self.current, "error": self.error, "model_name": self.model_name,
                "tool_call_id": self.call_id, "selection_record_id": self.finalized_id,
                "selection": self.result,
            }
            if include_logs:
                state["logs"] = self.logs.copy()
            return state

    def log(self, message: str) -> None:
        with self.lock:
            self.logs.append({"time": datetime.now().strftime("%H:%M:%S"), "message": message})

    def progress(self, completed: int, label: str) -> None:
        with self.lock:
            self.completed = completed
            self.current = label
            self.updated_at = monotonic()
