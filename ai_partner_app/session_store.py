"""Local JSON session storage for the AI partner app."""

from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any

from .config import PROJECT_ROOT

SESSION_NAME_RE = re.compile(r"^[A-Za-z0-9_-]+$")


def default_session_dir() -> Path:
    configured = os.environ.get("AI_PARTNER_SESSION_DIR")
    if configured:
        return Path(configured).expanduser()
    return PROJECT_ROOT / "session"


class SessionStore:
    def __init__(self, root: Path | None = None) -> None:
        self.root = Path(root or default_session_dir()).expanduser()

    def _path(self, session_name: str) -> Path:
        if not SESSION_NAME_RE.fullmatch(session_name):
            raise ValueError("会话名称包含非法字符")
        return self.root / f"{session_name}.json"

    def list(self) -> list[str]:
        if not self.root.exists():
            return []
        files = [p for p in self.root.glob("*.json") if p.is_file()]
        files.sort(key=lambda p: p.stat().st_mtime, reverse=True)
        return [p.stem for p in files]

    def load(self, session_name: str) -> dict[str, Any] | None:
        path = self._path(session_name)
        if not path.exists():
            return None
        data = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            raise ValueError("会话文件格式不正确")
        return data

    def save(
        self,
        session_name: str,
        messages: list[dict[str, str]],
        nick_name: str,
        nature: str,
    ) -> Path:
        path = self._path(session_name)
        self.root.mkdir(parents=True, exist_ok=True)
        temp_path = path.with_name(path.name + ".tmp")
        temp_path.write_text(
            json.dumps(
                {
                    "current_session": session_name,
                    "messages": messages,
                    "nick_name": nick_name,
                    "nature": nature,
                },
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )
        temp_path.replace(path)
        return path

    def delete(self, session_name: str) -> bool:
        path = self._path(session_name)
        if path.exists():
            path.unlink()
            return True
        return False
