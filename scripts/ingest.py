"""
CLI Data Ingestion Script — Batch-ingests local PDF files into ChromaDB.
"""

import argparse
import os
import shutil
import sys
import time
from pathlib import Path

from langchain_community.document_loaders import DirectoryLoader, PyPDFLoader
from langchain_community.embeddings import SentenceTransformerEmbeddings
from langchain_community.vectorstores import Chroma
from langchain_text_splitters import RecursiveCharacterTextSplitter

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from config.settings import (
    CHROMA_COLLECTION_NAME,
    CHUNK_OVERLAP,
    CHUNK_SIZE,
    DATA_DIR,
    EMBEDDING_MODEL_NAME,
    VECTORSTORE_DIR,
)


def load_documents(pdf_dir: str) -> list:
    """Recursively load every PDF in pdf_dir."""
    if not os.path.isdir(pdf_dir):
        print(f"[ERROR] Directory '{pdf_dir}' does not exist.")
        sys.exit(1)

    pdf_files = list(Path(pdf_dir).rglob("*.pdf"))
    if not pdf_files:
        print(f"[ERROR] No PDF files found in '{pdf_dir}'.")
        sys.exit(1)

    print(f"[1/4] Loading {len(pdf_files)} PDF file(s) from '{pdf_dir}' ...")
    loader = DirectoryLoader(
        path=pdf_dir,
        glob="**/*.pdf",
        loader_cls=PyPDFLoader,
        show_progress=True,
        use_multithreading=True,
    )
    documents = loader.load()
    print(f"Loaded {len(documents)} page(s).\n")
    return documents


def split_documents(documents: list, chunk_size: int, chunk_overlap: int) -> list:
    """Split Document objects into smaller, overlapping text chunks."""
    print(f"[2/4] Splitting documents (chunk_size={chunk_size}, overlap={chunk_overlap}) ...")
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        length_function=len,
        is_separator_regex=False,
    )
    chunks = splitter.split_documents(documents)
    print(f"Created {len(chunks)} chunk(s).\n")
    return chunks


def get_embedding_function(model_name: str) -> SentenceTransformerEmbeddings:
    """Return a SentenceTransformer embedding function."""
    print(f"[3/4] Loading embedding model '{model_name}' ...")
    return SentenceTransformerEmbeddings(model_name=model_name)


def create_vector_store(
    chunks: list,
    embedding_fn: SentenceTransformerEmbeddings,
    persist_dir: str,
    collection_name: str,
) -> Chroma:
    """Embed chunks and persist them into ChromaDB."""
    print(f"[4/4] Writing {len(chunks)} chunks to ChromaDB at '{persist_dir}' ...")
    start = time.time()
    vector_store = Chroma.from_documents(
        documents=chunks,
        embedding=embedding_fn,
        persist_directory=persist_dir,
        collection_name=collection_name,
    )
    print(f"Vector store created in {round(time.time() - start, 2)}s.\n")
    return vector_store


def main():
    parser = argparse.ArgumentParser(description="Batch ingest PDFs into ChromaDB.")
    parser.add_argument(
        "--pdf-dir",
        default=str(DATA_DIR / "uploaded_pdfs"),
        help="Directory containing PDF files to ingest.",
    )
    parser.add_argument(
        "--persist-dir",
        default=str(VECTORSTORE_DIR),
        help="ChromaDB persistence directory.",
    )
    parser.add_argument(
        "--collection",
        default=CHROMA_COLLECTION_NAME,
        help="ChromaDB collection name.",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Recreate the persist directory without prompting.",
    )
    args = parser.parse_args()

    if os.path.isdir(args.persist_dir):
        if args.force:
            shutil.rmtree(args.persist_dir)
        else:
            answer = input(
                f"Existing vector store at '{args.persist_dir}'. Re-ingest? (y/N): "
            ).strip().lower()
            if answer != "y":
                print("Ingestion skipped.")
                return None
            shutil.rmtree(args.persist_dir)

    documents = load_documents(args.pdf_dir)
    chunks = split_documents(documents, CHUNK_SIZE, CHUNK_OVERLAP)
    embedding_fn = get_embedding_function(EMBEDDING_MODEL_NAME)
    return create_vector_store(chunks, embedding_fn, args.persist_dir, args.collection)


if __name__ == "__main__":
    main()
