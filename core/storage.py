"""Atomic JSON workspace persistence for the single-user prototype.

The temporary file is created beside the destination so replacement occurs
on the same filesystem. This protects against partial writes, not concurrent
writer conflicts; the current MVP has no file locking.
"""
from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path
from typing import Any

from .validation import ValidationError


EMPTY_WORKSPACE = {"schema_version": 1, "organization": {}, "assets": [], "evidence": [],
                   "recommendations": [], "mappings": [], "review_history": []}


class WorkspaceStore:
    def __init__(self, path: str | Path):
        self.path = Path(path)

    def load(self) -> dict[str, Any]:
        """Load and check the workspace envelope; never silently reset damage."""
        if not self.path.exists():
            return json.loads(json.dumps(EMPTY_WORKSPACE))
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, UnicodeDecodeError) as exc:
            raise ValidationError(f"workspace JSON is malformed: {self.path}") from exc
        if not isinstance(data, dict) or data.get("schema_version") != 1:
            raise ValidationError("unsupported or invalid workspace schema")
        for key, expected in (("assets", list), ("evidence", list), ("mappings", list), ("review_history", list), ("recommendations", list), ("organization", dict)):
            if not isinstance(data.get(key), expected):
                raise ValidationError(f"workspace field {key} has invalid type")
        return data

    def save(self, data: dict[str, Any]) -> None:
        """Write a complete temporary document, flush it, then replace atomically."""
        self.path.parent.mkdir(parents=True, exist_ok=True)
        payload = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
        # Same-directory temp files allow os.replace to act as an atomic rename.
        fd, temporary = tempfile.mkstemp(prefix=self.path.name + ".", suffix=".tmp", dir=self.path.parent)
        try:
            with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as stream:
                stream.write(payload)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary, self.path)
        except Exception:
            try:
                os.unlink(temporary)
            except FileNotFoundError:
                pass
            raise
