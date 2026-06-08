"""
File-based session persistence.
Each session is stored as a JSON file under data/sessions/.
Thread-safe with a reentrant lock.
"""

import json
import os
import threading
from pathlib import Path
from typing import Optional


class SessionStore:
    """Thread-safe file-backed session storage."""

    def __init__(self, store_dir: str = "data/sessions"):
        self._store_dir = Path(store_dir)
        self._store_dir.mkdir(parents=True, exist_ok=True)
        self._sessions: dict[str, dict] = {}
        self._lock = threading.Lock()

        # Load existing sessions from disk
        self._load_all()

    # ── Public API ─────────────────────────────────────────────────

    def get(self, session_id: str) -> Optional[dict]:
        """Get a session by ID, or None."""
        with self._lock:
            return self._sessions.get(session_id)

    def set(self, session_id: str, data: dict):
        """Create or overwrite a session in memory and persist to disk."""
        with self._lock:
            self._sessions[session_id] = data
            self._save_one(session_id)

    def update(self, session_id: str, partial: dict):
        """Merge partial data into an existing session (incremental write)."""
        with self._lock:
            if session_id in self._sessions:
                self._sessions[session_id].update(partial)
                self._save_one(session_id)

    def exists(self, session_id: str) -> bool:
        """Check if a session exists."""
        with self._lock:
            return session_id in self._sessions

    def list_ids(self) -> list[str]:
        """Return all active session IDs."""
        with self._lock:
            return list(self._sessions.keys())

    # ── Internal ───────────────────────────────────────────────────

    def _file_path(self, session_id: str) -> Path:
        return self._store_dir / f"{session_id}.json"

    def _save_one(self, session_id: str):
        """Write a single session to disk."""
        data = self._sessions.get(session_id)
        if data is None:
            return
        # Deep copy to avoid writing non-serializable objects (like asyncio.Queue)
        serializable = _make_serializable(data)
        with open(self._file_path(session_id), "w", encoding="utf-8") as f:
            json.dump(serializable, f, ensure_ascii=False, indent=2)

    def _load_all(self):
        """Load all existing session files from disk."""
        loaded = 0
        for fp in self._store_dir.glob("*.json"):
            try:
                with open(fp, "r", encoding="utf-8") as f:
                    data = json.load(f)
                sid = fp.stem
                self._sessions[sid] = data
                loaded += 1
            except Exception:
                pass
        if loaded:
            print(f"[SessionStore] Loaded {loaded} existing sessions from {self._store_dir}")


def _make_serializable(obj):
    """Recursively remove non-JSON-serializable fields (like asyncio.Queue)."""
    if isinstance(obj, dict):
        return {k: _make_serializable(v) for k, v in obj.items() if not _is_blacklisted(k, v)}
    elif isinstance(obj, list):
        return [_make_serializable(v) for v in obj]
    elif isinstance(obj, (str, int, float, bool, type(None))):
        return obj
    else:
        return str(obj)


def _is_blacklisted(key: str, value) -> bool:
    """Filter out runtime-only objects that can't be serialized."""
    blacklist_keys = {"events", "queue", "_lock", "lock"}
    if key in blacklist_keys:
        return True
    # asyncio.Queue
    if type(value).__name__ == "Queue":
        return True
    return False
