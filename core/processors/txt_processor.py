"""
TXT Processor — Simple text file reader.
Returns text_blocks only (no images/tables).
"""

import logging
from pathlib import Path

from core.processors.base import chunk_paragraphs_to_blocks

logger = logging.getLogger(__name__)


class TxtProcessor:
    """Reads .txt files and returns text blocks."""

    def process(self, txt_path: Path, scope: str = "default"):
        """
        Process a TXT file.
        Returns: (text_blocks, image_paths, table_data)
        """
        txt_path = Path(txt_path)
        source_name = txt_path.name
        logger.info("Processing TXT: %s", source_name)

        text_blocks = []
        image_paths = []
        table_data = []

        try:
            content = None
            for encoding in ("utf-8-sig", "utf-8", "latin-1", "cp1252"):
                try:
                    with open(txt_path, "r", encoding=encoding) as f:
                        content = f.read()
                    break
                except UnicodeDecodeError:
                    continue

            if content is None:
                logger.error("Could not decode %s", source_name)
                return text_blocks, image_paths, table_data

            if not content.strip():
                logger.warning("TXT file is empty: %s", source_name)
                return text_blocks, image_paths, table_data

            paragraphs = content.split("\n\n")
            text_blocks = chunk_paragraphs_to_blocks(
                paragraphs=paragraphs,
                source_name=source_name,
                max_chars=3000,
                extraction_method="txt",
                joiner="\n\n",
            )
        except Exception as exc:
            logger.error("TXT processing failed: %s", exc)

        logger.info("TXT extraction — Text: %s blocks", len(text_blocks))
        return text_blocks, image_paths, table_data
