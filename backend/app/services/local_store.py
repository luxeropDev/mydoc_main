import json
import threading
from pathlib import Path
from typing import Any


class JsonFileStore:
    """Thread-safe local JSON storage used ONLY for non-API demo features (Smart Visit & local protocol drafts)."""

    def __init__(self, file_path: Path) -> None:
        self._path = file_path
        self._lock = threading.Lock()
        self._path.parent.mkdir(parents=True, exist_ok=True)

    def read_all(self) -> list[dict[str, Any]]:
        with self._lock:
            if not self._path.exists():
                return []
            try:
                raw = self._path.read_text(encoding="utf-8")
                data = json.loads(raw)
                return data if isinstance(data, list) else []
            except (OSError, json.JSONDecodeError):
                return []

    def write_all(self, items: list[dict[str, Any]]) -> None:
        with self._lock:
            self._path.parent.mkdir(parents=True, exist_ok=True)
            tmp = self._path.with_suffix(".tmp")
            tmp.write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8")
            tmp.replace(self._path)
