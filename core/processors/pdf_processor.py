"""
PDF Processor — Multimodal PDF Splitter.
Extracts text, images, and tables from PDF files into separate pipelines.
"""

import logging
from pathlib import Path

import fitz  # PyMuPDF
import pdfplumber

from config.settings import DATA_DIR
from core.processors.base import build_table_entry, sanitize_stem, save_extracted_image

logger = logging.getLogger(__name__)


class PDFProcessor:
    """Splits a PDF into three streams: text blocks, images, and tables."""

    def __init__(self):
        self.images_root = DATA_DIR / "extracted_images"
        self.tables_root = DATA_DIR / "extracted_tables"
        self.texts_root = DATA_DIR / "processed_texts"
        self._ensure_dirs()

    def _ensure_dirs(self):
        """Create base output directories if they do not exist."""
        for directory in (
            self.images_root,
            self.tables_root,
            self.texts_root,
            DATA_DIR / "uploaded_pdfs",
        ):
            directory.mkdir(parents=True, exist_ok=True)

    def process(self, pdf_path: Path, scope: str = "default"):
        """
        Process a PDF file and return:
            text_blocks: list of dicts with {text, page, source, extraction_method}
            image_paths: list of dicts with {path, page, source}
            table_data:  list of dicts with {dataframe, page, source, markdown, csv_path}
        """
        pdf_path = Path(pdf_path)
        source_name = pdf_path.name
        safe_stem = sanitize_stem(pdf_path.stem)
        images_dir = self.images_root / scope
        tables_dir = self.tables_root / scope
        texts_dir = self.texts_root / scope
        logger.info("Processing PDF: %s", source_name)

        text_blocks = []
        image_paths = []
        table_data = []

        # --- Extract images with PyMuPDF ---
        doc = None
        try:
            doc = fitz.open(str(pdf_path))
            for page_num in range(len(doc)):
                page = doc[page_num]
                for img_idx, img_info in enumerate(page.get_images(full=True)):
                    try:
                        xref = img_info[0]
                        base_image = doc.extract_image(xref)
                        if not base_image:
                            continue
                        img_ext = base_image.get("ext", "png")
                        img_filename = f"{safe_stem}_p{page_num + 1}_img{img_idx + 1}.{img_ext}"
                        saved_path = save_extracted_image(
                            base_image["image"], images_dir, img_filename
                        )
                        if saved_path:
                            image_paths.append(
                                {
                                    "path": str(saved_path),
                                    "page": page_num + 1,
                                    "source": source_name,
                                }
                            )
                    except Exception as exc:
                        logger.warning(
                            "Failed to extract image %s from page %s: %s",
                            img_idx,
                            page_num + 1,
                            exc,
                        )
        except Exception as exc:
            logger.error("PyMuPDF extraction failed: %s", exc)
        finally:
            if doc is not None:
                doc.close()

        # --- Extract text and tables with pdfplumber ---
        full_text_dump = []
        try:
            with pdfplumber.open(str(pdf_path)) as pdf:
                for page_num, page in enumerate(pdf.pages):
                    try:
                        page_text = page.extract_text()
                        if page_text and page_text.strip():
                            text_blocks.append(
                                {
                                    "text": page_text.strip(),
                                    "page": page_num + 1,
                                    "source": source_name,
                                    "extraction_method": "pdfplumber",
                                }
                            )
                            full_text_dump.append(
                                f"--- Page {page_num + 1} ---\n{page_text.strip()}\n"
                            )
                    except Exception as exc:
                        logger.warning(
                            "Failed to extract text on page %s: %s", page_num + 1, exc
                        )

                    for tbl_idx, table in enumerate(page.extract_tables() or []):
                        try:
                            csv_filename = f"{safe_stem}_p{page_num + 1}_tbl{tbl_idx + 1}.csv"
                            entry = build_table_entry(
                                rows=table,
                                page_num=page_num + 1,
                                source_name=source_name,
                                tables_dir=tables_dir,
                                csv_filename=csv_filename,
                                extraction_method="pdfplumber",
                            )
                            if entry:
                                table_data.append(entry)
                        except Exception as exc:
                            logger.warning(
                                "Failed to process table %s on page %s: %s",
                                tbl_idx,
                                page_num + 1,
                                exc,
                            )
        except Exception as exc:
            logger.error("pdfplumber extraction failed: %s", exc)

        # --- Save extracted text to .txt ---
        if full_text_dump:
            try:
                texts_dir.mkdir(parents=True, exist_ok=True)
                txt_save_path = texts_dir / f"{safe_stem}.txt"
                with open(txt_save_path, "w", encoding="utf-8") as f:
                    f.write("\n".join(full_text_dump))
                logger.info("Saved extracted text to %s", txt_save_path)
            except Exception as exc:
                logger.warning("Failed to save extracted text to .txt: %s", exc)

        logger.info(
            "PDF extraction complete — Text: %s pages, Images: %s, Tables: %s",
            len(text_blocks),
            len(image_paths),
            len(table_data),
        )
        return text_blocks, image_paths, table_data
