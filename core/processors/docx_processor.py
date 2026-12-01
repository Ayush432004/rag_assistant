"""
DOCX Processor — Extract text, images, and tables from .docx files.
Returns the same tuple shape as PDFProcessor for pipeline compatibility.
"""

import logging
from pathlib import Path

from config.settings import DATA_DIR
from core.processors.base import (
    build_table_entry,
    chunk_paragraphs_to_blocks,
    sanitize_stem,
    save_extracted_image,
)

logger = logging.getLogger(__name__)

_CONTENT_TYPE_EXT_MAP = {
    "jpeg": "jpg",
    "svg+xml": "svg",
    "x-emf": "emf",
    "x-wmf": "wmf",
}


class DocxProcessor:
    """Splits a DOCX into text blocks, images, and tables."""

    def __init__(self):
        self.images_root = DATA_DIR / "extracted_images"
        self.tables_root = DATA_DIR / "extracted_tables"
        self.images_root.mkdir(parents=True, exist_ok=True)
        self.tables_root.mkdir(parents=True, exist_ok=True)

    def process(self, docx_path: Path, scope: str = "default"):
        """
        Process a DOCX file.
        Returns: (text_blocks, image_paths, table_data)
        """
        docx_path = Path(docx_path)
        source_name = docx_path.name
        safe_stem = sanitize_stem(docx_path.stem)
        images_dir = self.images_root / scope
        tables_dir = self.tables_root / scope
        logger.info("Processing DOCX: %s", source_name)

        text_blocks = []
        image_paths = []
        table_data = []

        try:
            from docx import Document as DocxDocument

            doc = DocxDocument(str(docx_path))

            paragraphs = [para.text for para in doc.paragraphs if para.text.strip()]
            text_blocks = chunk_paragraphs_to_blocks(
                paragraphs=paragraphs,
                source_name=source_name,
                max_chars=3000,
                extraction_method="python-docx",
                joiner="\n",
            )

            img_idx = 0
            for rel in doc.part.rels.values():
                if "image" not in str(rel.reltype):
                    continue
                try:
                    image_data = rel.target_part.blob
                    raw_ext = rel.target_part.content_type.split("/")[-1].split(";")[0].lower()
                    ext = _CONTENT_TYPE_EXT_MAP.get(raw_ext, raw_ext)
                    img_filename = f"{safe_stem}_img{img_idx + 1}.{ext}"
                    saved_path = save_extracted_image(image_data, images_dir, img_filename)
                    if saved_path:
                        image_paths.append(
                            {
                                "path": str(saved_path),
                                "page": 1,
                                "source": source_name,
                            }
                        )
                        img_idx += 1
                except Exception as exc:
                    logger.warning("Failed to extract image from DOCX: %s", exc)

            for tbl_idx, table in enumerate(doc.tables):
                try:
                    rows_data = [
                        [cell.text.strip() for cell in row.cells]
                        for row in table.rows
                    ]
                    csv_filename = f"{safe_stem}_tbl{tbl_idx + 1}.csv"
                    entry = build_table_entry(
                        rows=rows_data,
                        page_num=1,
                        source_name=source_name,
                        tables_dir=tables_dir,
                        csv_filename=csv_filename,
                        extraction_method="python-docx",
                    )
                    if entry:
                        table_data.append(entry)
                except Exception as exc:
                    logger.warning("Failed to process DOCX table %s: %s", tbl_idx, exc)

        except ImportError:
            logger.error("python-docx is not installed. Install with: pip install python-docx")
        except Exception as exc:
            logger.error("DOCX processing failed: %s", exc)

        logger.info(
            "DOCX extraction — Text: %s blocks, Images: %s, Tables: %s",
            len(text_blocks),
            len(image_paths),
            len(table_data),
        )
        return text_blocks, image_paths, table_data
