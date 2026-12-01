"""
VectorStore Manager — ChromaDB operations with metadata filtering and notebook isolation.
"""

import logging
import os

from langchain_community.vectorstores import Chroma
from langchain_core.documents import Document

from config.settings import CHROMA_COLLECTION_NAME, VECTORSTORE_DIR

logger = logging.getLogger(__name__)


class VectorStoreManager:
    """Manages ChromaDB persistent vector store with content-type filtering and notebook isolation."""

    def __init__(self, embedding_model, persist_dir=None, collection_name=None):
        self.persist_dir = str(persist_dir or VECTORSTORE_DIR)
        self.embedding_model = embedding_model
        self.collection_name = collection_name or CHROMA_COLLECTION_NAME

        os.makedirs(self.persist_dir, exist_ok=True)

        self.vectorstore = self._init_vectorstore(self.collection_name)
        logger.info(
            "ChromaDB initialized at %s (collection: %s)",
            self.persist_dir,
            self.collection_name,
        )

    def _init_vectorstore(self, collection_name: str) -> Chroma:
        return Chroma(
            collection_name=collection_name,
            embedding_function=self.embedding_model,
            persist_directory=self.persist_dir,
            collection_metadata={"hnsw:space": "cosine"},
        )

    def reload_collection(self, collection_name: str):
        """Reload with a different collection (for notebook switching)."""
        self.collection_name = collection_name
        self.vectorstore = self._init_vectorstore(collection_name)
        logger.info("Reloaded ChromaDB collection: %s", collection_name)

    def add_documents(self, documents):
        """Add LangChain Document objects with metadata to the vector store."""
        if documents:
            self.vectorstore.add_documents(documents)
            logger.info("Added %s documents to ChromaDB", len(documents))

    @staticmethod
    def _build_where_clause(content_type_filter=None, source_file_filter=None):
        """Build a Chroma-compatible metadata filter clause."""
        clauses = []

        if content_type_filter:
            clauses.append({"content_type": content_type_filter})

        if source_file_filter:
            if len(source_file_filter) == 1:
                clauses.append({"source": source_file_filter[0]})
            else:
                clauses.append({"source": {"$in": source_file_filter}})

        if not clauses:
            return None
        if len(clauses) == 1:
            return clauses[0]
        return {"$and": clauses}

    def get_collection_count(self) -> int:
        """Return total vectors currently stored in the active collection."""
        try:
            return int(self.vectorstore._collection.count())
        except Exception:
            return 0

    def get_retriever(
        self,
        content_type_filter=None,
        search_type="mmr",
        k=5,
        source_file_filter=None,
        lambda_mult=None,
    ):
        """Get a LangChain retriever bounded to available collection size."""
        total_count = max(self.get_collection_count(), 1)
        effective_k = min(max(1, int(k)), total_count)
        search_kwargs = {"k": effective_k}

        if search_type == "mmr":
            from config.settings import MMR_DIVERSITY_SCORE

            search_kwargs["lambda_mult"] = (
                MMR_DIVERSITY_SCORE if lambda_mult is None else lambda_mult
            )
            search_kwargs["fetch_k"] = min(max(20, effective_k * 4), total_count)

        filter_dict = self._build_where_clause(content_type_filter, source_file_filter)
        if filter_dict:
            search_kwargs["filter"] = filter_dict

        return self.vectorstore.as_retriever(
            search_type=search_type,
            search_kwargs=search_kwargs,
        )

    def similarity_search(self, query, content_type=None, k=5, source_file_filter=None):
        """Direct similarity search with optional content_type and source filters."""
        total_count = self.get_collection_count()
        if total_count == 0:
            return []
        effective_k = min(max(1, int(k)), total_count)
        filter_dict = self._build_where_clause(content_type, source_file_filter)
        return self.vectorstore.similarity_search(query, k=effective_k, filter=filter_dict)

    def similarity_search_with_relevance_scores(
        self, query, content_type=None, k=5, source_file_filter=None
    ):
        """Return (Document, relevance_score) tuples when the collection is non-empty."""
        total_count = self.get_collection_count()
        if total_count == 0:
            return []
        effective_k = min(max(1, int(k)), total_count)
        filter_dict = self._build_where_clause(content_type, source_file_filter)
        return self.vectorstore.similarity_search_with_relevance_scores(
            query, k=effective_k, filter=filter_dict
        )

    def get_documents_by_type(
        self, content_type: str, limit: int = 50, source_file_filter: list | None = None
    ) -> list:
        """Retrieve documents of a specific content type for summarization."""
        return self.get_all_documents(
            content_type_filter=content_type,
            source_file_filter=source_file_filter,
            limit=limit,
        )

    def get_all_documents(
        self, content_type_filter=None, source_file_filter=None, limit=None
    ) -> list:
        """Load persisted documents from the active collection."""
        try:
            collection = self.vectorstore._collection
            kwargs = {"include": ["documents", "metadatas"]}

            where_clause = self._build_where_clause(content_type_filter, source_file_filter)
            if where_clause:
                kwargs["where"] = where_clause
            if limit is not None:
                kwargs["limit"] = limit

            results = collection.get(**kwargs)
            if not results or not results.get("documents"):
                return []

            metadatas = results.get("metadatas") or []
            docs = []
            for idx, content in enumerate(results["documents"]):
                metadata = metadatas[idx] if idx < len(metadatas) and metadatas[idx] else {}
                docs.append(Document(page_content=content, metadata=metadata))
            return docs
        except Exception as exc:
            logger.warning(
                "Could not load documents from collection '%s': %s",
                self.collection_name,
                exc,
            )
            return []

    def delete_documents_by_source(self, source_filename: str):
        """Delete all chunks belonging to a specific source file."""
        try:
            collection = self.vectorstore._collection
            collection.delete(where={"source": source_filename})
            logger.info("Deleted all chunks from source: %s", source_filename)
        except Exception as exc:
            logger.warning(
                "Could not delete documents for source '%s': %s", source_filename, exc
            )

    def get_collection_stats(self):
        """Return count of documents in the active collection."""
        return {"total_chunks": self.get_collection_count()}

    def delete_collection(self):
        """Delete the active ChromaDB collection."""
        try:
            self.vectorstore.delete_collection()
            logger.info("ChromaDB collection deleted: %s", self.collection_name)
        except Exception as exc:
            logger.warning("Could not delete collection '%s': %s", self.collection_name, exc)

    def reset_all_collections(self):
        """Safely delete all collections via Chroma client API without breaking Windows file locks."""
        try:
            client = self.vectorstore._client
            for col in client.list_collections():
                col_name = col.name if hasattr(col, "name") else str(col)
                client.delete_collection(col_name)
            self.vectorstore = self._init_vectorstore(self.collection_name)
            logger.info("All ChromaDB collections cleared safely")
        except Exception as exc:
            logger.warning("Could not reset all collections cleanly: %s", exc)
            self.delete_collection()
            self.vectorstore = self._init_vectorstore(self.collection_name)
