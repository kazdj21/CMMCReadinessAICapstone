"""Append sanitized, structured run and tool events to a local JSONL file."""
from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path
from threading import Lock
from typing import Any
from uuid import uuid4


SECRET_KEY_PARTS = ("api_key", "apikey", "token", "secret", "password", "authorization")
TOKEN_PATTERN = re.compile(r"(?i)(sk-or-v1-|sk-)[a-z0-9_-]{12,}")
BEARER_PATTERN = re.compile(r"(?i)(bearer\s+)[a-z0-9._~+/=-]+")
INLINE_SECRET_PATTERN = re.compile(r"(?i)((?:api[-_]?key|authorization|token|secret|password)\s*[:=]\s*)[^\s,;]+")


def _safe(value: Any, key: str = "") -> Any:
    """Redact credential-like values and bound log size without changing tools."""
    if any(part in key.casefold() for part in SECRET_KEY_PARTS):
        return "[REDACTED]"
    if isinstance(value, dict):
        return {str(k): _safe(v, str(k)) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_safe(item) for item in value[:100]]
    if isinstance(value, str):
        safe = TOKEN_PATTERN.sub("[REDACTED]", value[:4000])
        safe = BEARER_PATTERN.sub(r"\1[REDACTED]", safe)
        return INLINE_SECRET_PATTERN.sub(r"\1[REDACTED]", safe)
    if value is None or isinstance(value, (bool, int, float)):
        return value
    return str(value)[:4000]


class ExecutionLogger:
    """Collect events for one agent run and append each event as it occurs."""

    _file_lock = Lock()

    def __init__(self, path: str | Path, model_id: str = "", scenario_id: str = ""):
        self.path = Path(path)
        self.run_id = str(uuid4())
        self.model_id = model_id
        self.scenario_id = scenario_id
        self.events: list[dict[str, Any]] = []

    def record(self, event: dict[str, Any]) -> None:
        """Store and immediately append one redacted event for crash resilience."""
        item = {"run_id": self.run_id,
                "timestamp_utc": datetime.now(timezone.utc).isoformat(),
                **_safe(event)}
        self.events.append(item)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        line = json.dumps(item, ensure_ascii=False, sort_keys=True) + "\n"
        with self._file_lock, self.path.open("a", encoding="utf-8") as stream:
            stream.write(line)
            stream.flush()

    def record_tool(self, name: str, arguments: dict[str, Any], status: str,
                    duration_ms: float, result: Any = None, error: str = "") -> None:
        """Record arguments and a compact result summary, not full evidence text."""
        self.record({"event": "tool", "tool_name": name, "tool_arguments": arguments,
                     "tool_status": status, "duration_ms": round(duration_ms, 2),
                     "returned_identifiers": _identifiers(result),
                     "error": error or None})

    def record_run(self, user_request: str, status: str, duration_ms: float,
                   final_response: str = "", step_count: int | None = None,
                   error: str = "") -> None:
        """Record the request and final status; the API key is never passed here."""
        self.record({"event": "run", "scenario_id": self.scenario_id or None,
                     "model_id": self.model_id, "user_request": user_request,
                     "tool_names": [e.get("tool_name") for e in self.events if e.get("event") == "tool"],
                     "status": status, "duration_ms": round(duration_ms, 2),
                     "step_count": step_count, "final_response": final_response,
                     "error": error or None})


def _identifiers(value: Any) -> dict[str, list[str]]:
    """Extract only useful identifiers/statuses from a tool result for logs."""
    found: dict[str, set[str]] = {}
    accepted = {"evidence_id", "requirement_id", "objective_id", "mapping_id",
                "asset_id", "family", "review_status", "status"}

    def visit(item: Any) -> None:
        if isinstance(item, dict):
            for key, child in item.items():
                if key in accepted and isinstance(child, (str, int, bool)):
                    found.setdefault(key, set()).add(str(child))
                visit(child)
        elif isinstance(item, (list, tuple)):
            for child in item:
                visit(child)

    visit(value)
    return {key: sorted(values)[:100] for key, values in sorted(found.items())}
