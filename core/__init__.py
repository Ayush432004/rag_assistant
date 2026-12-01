"""
Core backend — shim re-exports so that legacy flat imports like
    from core.auth_manager import AuthManager
still resolve after the code was reorganised into subpackages.
"""

# ── workspace ──────────────────────────────────────────────────────────────
from core.workspace.auth_manager import AuthManager          # noqa: F401
from core.workspace.notebook_manager import NotebookManager  # noqa: F401
from core.workspace.query_visibility import QueryVisibilityManager  # noqa: F401

# ── RAG ────────────────────────────────────────────────────────────────────
from core.rag.embedding_manager import EmbeddingManager      # noqa: F401
from core.rag.vectorstore_manager import VectorStoreManager  # noqa: F401
from core.rag.llm_manager import LLMManager                  # noqa: F401
from core.rag.memory_manager import MemoryManager            # noqa: F401
from core.rag.rag_chain import RAGChain                      # noqa: F401
from core.rag.retriever import AdvancedRetriever             # noqa: F401
from core.rag.summarizer import Summarizer                   # noqa: F401
from core.rag.question_suggester import QuestionSuggester    # noqa: F401
from core.rag.guardrails import Guardrails                   # noqa: F401
from core.rag.autocorrect_engine import AutocorrectEngine    # noqa: F401

# ── processors ────────────────────────────────────────────────────────────
from core.processors.pdf_processor import PDFProcessor       # noqa: F401
from core.processors.docx_processor import DocxProcessor     # noqa: F401
from core.processors.txt_processor import TxtProcessor       # noqa: F401

# ── pipelines ─────────────────────────────────────────────────────────────
from core.pipelines.text_pipeline import TextPipeline        # noqa: F401
from core.pipelines.image_pipeline import ImagePipeline      # noqa: F401
from core.pipelines.table_pipeline import TablePipeline      # noqa: F401
