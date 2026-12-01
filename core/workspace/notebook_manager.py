"""
Notebook Manager — CRUD operations for notebook isolation and multi-user sharing.
Each notebook has its own ChromaDB collection, file directory, and ownership/sharing list.
"""

import json
import logging
import shutil
import uuid
from datetime import datetime
from pathlib import Path

from config.settings import DATA_DIR, DEFAULT_NOTEBOOK_NAME, NOTEBOOKS_DIR

logger = logging.getLogger(__name__)


class NotebookManager:
    """Manages notebook lifecycle: create, delete, list, sharing, and file tracking."""

    def __init__(self, notebooks_dir: Path | None = None, data_dir: Path | None = None):
        self.notebooks_dir = notebooks_dir or NOTEBOOKS_DIR
        self.data_dir = data_dir or DATA_DIR
        self.notebooks_dir.mkdir(parents=True, exist_ok=True)

    def _get_notebook_path(self, notebook_id: str) -> Path:
        return self.notebooks_dir / f"{notebook_id}.json"

    def _get_notebook_pdf_dir(self, notebook_id: str) -> Path:
        return self.data_dir / "uploaded_pdfs" / notebook_id

    def _cleanup_notebook_artifacts(self, notebook_id: str):
        """Remove extracted artifacts associated with a notebook."""
        for folder in (
            self._get_notebook_pdf_dir(notebook_id),
            self.data_dir / "extracted_images" / notebook_id,
            self.data_dir / "extracted_tables" / notebook_id,
            self.data_dir / "processed_texts" / notebook_id,
        ):
            if folder.exists():
                shutil.rmtree(folder, ignore_errors=True)

    def create_notebook(self, name: str | None = None, owner_id: str | None = None) -> dict:
        """Create a new notebook with a unique ID, collection name, and empty file list."""
        notebook_id = uuid.uuid4().hex[:12]
        name = (name or "").strip() or DEFAULT_NOTEBOOK_NAME

        notebook = {
            "id": notebook_id,
            "name": name,
            "owner_id": owner_id,
            "shared_with": [],
            "created_at": datetime.now().isoformat(),
            "collection_name": f"rag_nb_{notebook_id}",
            "pdf_files": [],
            "stats": {
                "total_chunks": 0,
                "text_chunks": 0,
                "image_chunks": 0,
                "table_chunks": 0,
            },
        }

        self.save_notebook(notebook)
        self._get_notebook_pdf_dir(notebook_id).mkdir(parents=True, exist_ok=True)
        logger.info("Created notebook '%s' (ID: %s, owner: %s)", name, notebook_id, owner_id)
        return notebook

    def get_notebook(self, notebook_id: str) -> dict | None:
        """Load notebook metadata from disk."""
        if not notebook_id:
            return None
        path = self._get_notebook_path(notebook_id)
        if not path.exists():
            return None
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as exc:
            logger.error("Failed to load notebook %s: %s", notebook_id, exc)
            return None

    def save_notebook(self, notebook: dict):
        """Persist notebook metadata to disk."""
        notebook_id = notebook["id"]
        with open(self._get_notebook_path(notebook_id), "w", encoding="utf-8") as f:
            json.dump(notebook, f, indent=2, ensure_ascii=False)

    def can_access(self, notebook: dict, user_id: str | None) -> bool:
        """Check whether a user can view/use the given notebook."""
        if user_id is None:
            return True
        owner_id = notebook.get("owner_id")
        if owner_id is None or owner_id == user_id:
            return True
        return user_id in notebook.get("shared_with", [])

    def list_notebooks(self, user_id: str | None = None) -> list[dict]:
        """List accessible notebooks sorted by creation date (newest first)."""
        notebooks = []
        for path in self.notebooks_dir.glob("*.json"):
            try:
                with open(path, "r", encoding="utf-8") as f:
                    nb = json.load(f)
                if self.can_access(nb, user_id):
                    notebooks.append(nb)
            except Exception as exc:
                logger.warning("Skipping corrupt notebook file %s: %s", path, exc)
        notebooks.sort(key=lambda nb: nb.get("created_at", ""), reverse=True)
        return notebooks

    def share_notebook(self, notebook_id: str, target_user_id: str) -> bool:
        """Grant another user access to a notebook."""
        notebook = self.get_notebook(notebook_id)
        if not notebook or not target_user_id:
            return False
        shared = notebook.setdefault("shared_with", [])
        if target_user_id != notebook.get("owner_id") and target_user_id not in shared:
            shared.append(target_user_id)
            self.save_notebook(notebook)
        return True

    def unshare_notebook(self, notebook_id: str, target_user_id: str) -> bool:
        """Revoke another user's access to a notebook."""
        notebook = self.get_notebook(notebook_id)
        if not notebook:
            return False
        shared = notebook.get("shared_with", [])
        if target_user_id in shared:
            shared.remove(target_user_id)
            self.save_notebook(notebook)
        return True

    def delete_notebook(self, notebook_id: str):
        """Delete notebook metadata and uploaded/extracted files."""
        json_path = self._get_notebook_path(notebook_id)
        if json_path.exists():
            json_path.unlink()
        self._cleanup_notebook_artifacts(notebook_id)
        logger.info("Deleted notebook %s", notebook_id)

    def reset_all_notebooks(self, user_id: str | None = None):
        """Clear all registered files and stats from notebooks after a DB wipe."""
        for notebook in self.list_notebooks(user_id=user_id):
            notebook["pdf_files"] = []
            notebook["stats"] = {
                "total_chunks": 0,
                "text_chunks": 0,
                "image_chunks": 0,
                "table_chunks": 0,
            }
            self.save_notebook(notebook)
            self._cleanup_notebook_artifacts(notebook["id"])
            self._get_notebook_pdf_dir(notebook["id"]).mkdir(parents=True, exist_ok=True)

    def add_pdf_to_notebook(self, notebook_id: str, filename: str, chunk_stats: dict):
        """Register a processed document in the notebook's metadata."""
        notebook = self.get_notebook(notebook_id)
        if not notebook:
            return

        existing_names = [p["filename"] for p in notebook["pdf_files"]]
        if filename in existing_names:
            return

        notebook["pdf_files"].append(
            {
                "filename": filename,
                "added_at": datetime.now().isoformat(),
                "text_chunks": chunk_stats.get("text_chunks", 0),
                "image_chunks": chunk_stats.get("image_chunks", 0),
                "table_chunks": chunk_stats.get("table_chunks", 0),
            }
        )

        notebook["stats"]["total_chunks"] += chunk_stats.get("total_chunks", 0)
        notebook["stats"]["text_chunks"] += chunk_stats.get("text_chunks", 0)
        notebook["stats"]["image_chunks"] += chunk_stats.get("image_chunks", 0)
        notebook["stats"]["table_chunks"] += chunk_stats.get("table_chunks", 0)

        self.save_notebook(notebook)
        logger.info("Added '%s' to notebook %s", filename, notebook_id)

    def remove_pdf_from_notebook(self, notebook_id: str, filename: str):
        """Unregister a document from the notebook and delete its stored upload."""
        notebook = self.get_notebook(notebook_id)
        if not notebook:
            return

        pdf_entry = next(
            (p for p in notebook["pdf_files"] if p["filename"] == filename),
            None,
        )

        if pdf_entry:
            notebook["pdf_files"].remove(pdf_entry)
            notebook["stats"]["total_chunks"] -= (
                pdf_entry.get("text_chunks", 0)
                + pdf_entry.get("image_chunks", 0)
                + pdf_entry.get("table_chunks", 0)
            )
            notebook["stats"]["text_chunks"] -= pdf_entry.get("text_chunks", 0)
            notebook["stats"]["image_chunks"] -= pdf_entry.get("image_chunks", 0)
            notebook["stats"]["table_chunks"] -= pdf_entry.get("table_chunks", 0)

            for key in notebook["stats"]:
                notebook["stats"][key] = max(0, notebook["stats"][key])

            self.save_notebook(notebook)

        pdf_path = self._get_notebook_pdf_dir(notebook_id) / filename
        if pdf_path.exists():
            pdf_path.unlink()

        logger.info("Removed '%s' from notebook %s", filename, notebook_id)

    def get_notebook_pdf_names(self, notebook_id: str) -> list[str]:
        """Return list of document filenames belonging to a notebook."""
        notebook = self.get_notebook(notebook_id)
        if not notebook:
            return []
        return [p["filename"] for p in notebook.get("pdf_files", [])]
