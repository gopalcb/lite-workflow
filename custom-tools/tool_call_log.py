"""Keep one private, atomically updated JSON history per workspace tool."""

import fcntl
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from tempfile import NamedTemporaryFile
from uuid import uuid4

DATA = Path(os.environ.get("CODEX_TOOL_CALLING_DATA") or Path(__file__).parent / "tool-calling-data")


def record(tool: str, call_id: str, **fields: object) -> None:
    DATA.mkdir(mode=0o700, parents=True, exist_ok=True)
    path = DATA / f"{tool}.json"
    with (DATA / f".{tool}.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        records = json.loads(path.read_text(encoding="utf-8")) if path.exists() else []
        entry = next((item for item in records if item["id"] == call_id), None)
        if entry is None:
            entry = {"id": call_id, "created_at": datetime.now(timezone.utc).isoformat()}
            records.append(entry)
        entry.update(fields, updated_at=datetime.now(timezone.utc).isoformat())
        pending = None
        try:
            with NamedTemporaryFile(mode="w", encoding="utf-8", dir=DATA, delete=False) as stream:
                pending = Path(stream.name)
                json.dump(records, stream, ensure_ascii=False, indent=2)
                stream.write("\n")
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(pending, path)
        finally:
            if pending:
                pending.unlink(missing_ok=True)


def start(tool: str, **inputs: object) -> str:
    call_id = uuid4().hex
    record(tool, call_id, status="started", input=inputs)
    return call_id
