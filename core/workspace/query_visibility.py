"""
Query Visibility — Manages persistent message visibility (local/private vs group) per notebook.
"""

import json
import logging
from datetime import datetime
from pathlib import Path

from config.settings import MESSAGES_DIR

logger = logging.getLogger(__name__)


class QueryVisibilityManager:
    """Manages persisted notebook messages with group/private visibility rules."""

    def __init__(self, messages_dir: Path | None = None):
        self.messages_dir = messages_dir or MESSAGES_DIR
        self.messages_dir.mkdir(parents=True, exist_ok=True)

    def _get_messages_path(self, notebook_id: str) -> Path:
        return self.messages_dir / f"{notebook_id}_messages.json"

    def _load_messages(self, notebook_id: str) -> list[dict]:
        path = self._get_messages_path(notebook_id)
        if not path.exists():
            return []
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return []

    def _save_messages(self, notebook_id: str, messages: list[dict]):
        path = self._get_messages_path(notebook_id)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(messages, f, indent=2, ensure_ascii=False)

    def save_message(
        self,
        notebook_id: str,
        user_id: str,
        role: str,
        content: str,
        sources: list | None = None,
        visibility: str = "group",
        display_name: str | None = None,
        timestamp: str | None = None,
    ) -> dict:
        """Persist a chat message with visibility metadata and return the stored record."""
        messages = self._load_messages(notebook_id)
        record = {
            "user_id": user_id or "local",
            "display_name": display_name or "",
            "role": role,
            "content": content,
            "sources": sources or [],
            "visibility": visibility if visibility in ("local", "group") else "group",
            "timestamp": timestamp or datetime.now().strftime("%H:%M"),
            "date": datetime.now().isoformat(),
        }
        messages.append(record)
        self._save_messages(notebook_id, messages)
        return record

    def get_visible_messages(self, notebook_id: str, user_id: str | None = None) -> list[dict]:
        """Return messages visible to the specified user."""
        messages = self._load_messages(notebook_id)
        if not user_id:
            return [m for m in messages if m.get("visibility", "group") == "group"]
        return [
            msg
            for msg in messages
            if msg.get("visibility", "group") == "group" or msg.get("user_id") == user_id
        ]

    def clear_messages(self, notebook_id: str, user_id: str | None = None, clear_all: bool = False):
        """
        Clear chat messages for a notebook.
        If clear_all=True or user_id is None, clears all messages in the notebook.
        Otherwise removes the user's private messages and messages authored by that user.
        """
        if clear_all or not user_id:
            self.delete_notebook_messages(notebook_id)
            return

        messages = self._load_messages(notebook_id)
        remaining = [m for m in messages if m.get("user_id") != user_id]
        if remaining:
            self._save_messages(notebook_id, remaining)
        else:
            self.delete_notebook_messages(notebook_id)

    def delete_notebook_messages(self, notebook_id: str):
        """Delete all persisted messages for a notebook."""
        path = self._get_messages_path(notebook_id)
        if path.exists():
            path.unlink()
