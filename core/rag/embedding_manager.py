"""
Embedding Manager — HuggingFace sentence-transformers wrapper with fast local-first loading.
"""

import logging
import os

from langchain_core.embeddings import Embeddings
from sentence_transformers import SentenceTransformer

from config.settings import EMBEDDING_MODEL_NAME

logger = logging.getLogger(__name__)


class LocalSentenceTransformerEmbeddings(Embeddings):
    """LangChain Embeddings wrapper around SentenceTransformer with offline-first cache lookup."""

    def __init__(self, model_name: str, device: str = "cpu", normalize: bool = True):
        os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")
        self.model_name = model_name
        self.normalize = normalize

        try:
            self.client = SentenceTransformer(
                model_name, device=device, local_files_only=True
            )
            logger.info("Loaded embedding model from local cache: %s", model_name)
        except Exception:
            logger.info("Downloading embedding model: %s", model_name)
            self.client = SentenceTransformer(model_name, device=device)

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        embeddings = self.client.encode(
            list(texts),
            normalize_embeddings=self.normalize,
            show_progress_bar=False,
        )
        return embeddings.tolist()

    def embed_query(self, text: str) -> list[float]:
        embedding = self.client.encode(
            text,
            normalize_embeddings=self.normalize,
            show_progress_bar=False,
        )
        return embedding.tolist()


class EmbeddingManager:
    """Manages the embedding model for vectorization."""

    def __init__(self, model_name=None):
        self.model_name = model_name or EMBEDDING_MODEL_NAME
        logger.info("Initializing embedding model: %s", self.model_name)
        self.model = LocalSentenceTransformerEmbeddings(
            model_name=self.model_name,
            device="cpu",
            normalize=True,
        )

    def get_embeddings(self):
        """Return the LangChain-compatible embedding function."""
        return self.model
