"""
Auth Manager — JSON-based user authentication with PBKDF2-SHA256 hashing.
Stores users in data/users.json and optional session persistence in data/session.json.
"""

import hashlib
import json
import logging
import uuid
from datetime import datetime

from config.settings import DATA_DIR

logger = logging.getLogger(__name__)

USERS_FILE = DATA_DIR / "users.json"
SESSION_FILE = DATA_DIR / "session.json"


class AuthManager:
    """Manages user authentication and session persistence using JSON storage."""

    def __init__(self, data_dir=None):
        self.data_dir = data_dir or DATA_DIR
        self.users_file = self.data_dir / "users.json"
        self.session_file = self.data_dir / "session.json"
        self.data_dir.mkdir(parents=True, exist_ok=True)
        if not self.users_file.exists():
            self._save_users({})

    def _load_users(self) -> dict:
        try:
            with open(self.users_file, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}

    def _save_users(self, users: dict):
        with open(self.users_file, "w", encoding="utf-8") as f:
            json.dump(users, f, indent=2, ensure_ascii=False)

    @staticmethod
    def _hash_password(password: str, salt: str | None = None, algo: str = "pbkdf2_sha256") -> tuple:
        """Hash password with salt using PBKDF2-HMAC-SHA256 (or legacy SHA-256 for verification)."""
        if salt is None:
            salt = uuid.uuid4().hex[:16]
        if algo == "sha256":
            hashed = hashlib.sha256((salt + password).encode("utf-8")).hexdigest()
        else:
            hashed = hashlib.pbkdf2_hmac(
                "sha256", password.encode("utf-8"), salt.encode("utf-8"), 100_000
            ).hex()
        return hashed, salt

    def register(self, username: str, display_name: str, password: str) -> tuple:
        """Register a new user. Returns (success, message, user_id)."""
        username = (username or "").strip()
        display_name = (display_name or "").strip()
        if len(username) < 3:
            return False, "Username must be at least 3 characters", None
        if len(password or "") < 4:
            return False, "Password must be at least 4 characters", None

        users = self._load_users()
        for user in users.values():
            if user["username"].lower() == username.lower():
                return False, "Username already exists", None

        user_id = uuid.uuid4().hex[:12]
        hashed, salt = self._hash_password(password, algo="pbkdf2_sha256")

        users[user_id] = {
            "username": username,
            "display_name": display_name or username,
            "password_hash": hashed,
            "salt": salt,
            "hash_algo": "pbkdf2_sha256",
            "created_at": datetime.now().isoformat(),
        }

        self._save_users(users)
        logger.info("New user registered: %s (ID: %s)", username, user_id)
        return True, "Registration successful!", user_id

    def login(self, username: str, password: str) -> tuple:
        """Authenticate a user. Returns (success, message, user_data)."""
        username = (username or "").strip()
        users = self._load_users()

        for uid, user in users.items():
            if user["username"].lower() != username.lower():
                continue
            algo = user.get("hash_algo", "sha256")
            hashed, _ = self._hash_password(password or "", user["salt"], algo=algo)
            if hashed == user["password_hash"]:
                user_data = {
                    "user_id": uid,
                    "username": user["username"],
                    "display_name": user["display_name"],
                }
                logger.info("User logged in: %s", username)
                return True, "Login successful!", user_data
            return False, "Incorrect password", None

        return False, "Username not found", None

    def get_all_users(self) -> list[dict]:
        """Return public profile info for all registered users."""
        users = self._load_users()
        return [
            {"user_id": uid, "username": u["username"], "display_name": u["display_name"]}
            for uid, u in users.items()
        ]

    def get_user(self, user_id: str) -> dict | None:
        """Get public user profile by ID."""
        users = self._load_users()
        user = users.get(user_id)
        if user:
            return {
                "user_id": user_id,
                "username": user["username"],
                "display_name": user["display_name"],
            }
        return None

    def save_session(self, user_data: dict):
        """Persist active session to disk so login survives browser refresh."""
        try:
            with open(self.session_file, "w", encoding="utf-8") as f:
                json.dump(
                    {
                        "user_data": user_data,
                        "timestamp": datetime.now().isoformat(),
                    },
                    f,
                    indent=2,
                )
        except Exception as exc:
            logger.warning("Failed to save session: %s", exc)

    def load_session(self) -> dict | None:
        """Load saved session from disk if the user still exists."""
        try:
            if not self.session_file.exists():
                return None
            with open(self.session_file, "r", encoding="utf-8") as f:
                data = json.load(f)
            user_data = data.get("user_data")
            if user_data and user_data.get("user_id") and self.get_user(user_data["user_id"]):
                return user_data
        except Exception as exc:
            logger.warning("Failed to load session: %s", exc)
        return None

    def clear_session(self):
        """Remove saved session on logout."""
        try:
            if self.session_file.exists():
                self.session_file.unlink()
        except Exception as exc:
            logger.warning("Failed to clear session: %s", exc)
