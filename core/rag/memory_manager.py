"""
Memory Manager — Per-notebook conversation buffer memory for chat history.
"""

import logging

logger = logging.getLogger(__name__)


class MemoryManager:
    """Manages conversation memory isolated per notebook."""

    def __init__(self):
        self._histories: dict[str, list[dict]] = {}

    def get_memory(self):
        """Return self for compatibility."""
        return self

    def save_context(self, inputs, outputs, notebook_id="default"):
        """Save a new question/answer turn for the given notebook."""
        history = self._histories.setdefault(notebook_id, [])
        history.append(
            {
                "input": inputs.get("input", ""),
                "output": outputs.get("output", ""),
            }
        )

    def clear_memory(self, notebook_id=None):
        """Clear conversation history for one notebook or all notebooks."""
        if notebook_id is None:
            self._histories.clear()
        else:
            self._histories.pop(notebook_id, None)
        logger.info("Conversation memory cleared (notebook=%s)", notebook_id or "all")

    def get_chat_history(self, notebook_id="default") -> list[dict]:
        """Return the chat history for a notebook as a list of turn dicts."""
        return list(self._histories.get(notebook_id, []))

    def format_history(self, notebook_id="default", max_turns=4) -> str:
        """Format recent conversation turns into a concise prompt block."""
        history = self._histories.get(notebook_id, [])
        if not history:
            return "No prior conversation."
        recent = history[-max_turns:]
        lines = []
        for turn in recent:
            q = (turn.get("input") or "").strip()
            a = (turn.get("output") or "").strip()
            if q:
                lines.append(f"User: {q}")
            if a:
                lines.append(f"Assistant: {a[:400]}")
        return "\n".join(lines) if lines else "No prior conversation."

    def sync_from_messages(self, messages: list[dict], notebook_id="default"):
        """Rebuild turn memory from persisted user/assistant message dicts."""
        turns = []
        pending_user = None
        for msg in messages:
            role = msg.get("role")
            content = msg.get("content", "")
            if role == "user":
                pending_user = content
            elif role == "assistant" and pending_user is not None:
                turns.append({"input": pending_user, "output": content})
                pending_user = None
        self._histories[notebook_id] = turns
