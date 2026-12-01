"""Shared helper utilities for document processors."""

import logging
import re
from pathlib import Path

import pandas as pd

logger = logging.getLogger(__name__)


def sanitize_stem(name: str) -> str:
    """Sanitize a filename stem so generated asset paths remain safe and collision-resistant."""
    cleaned = re.sub(r"[^a-zA-Z0-9._-]+", "_", name).strip("_")
    return cleaned or "document"


def save_extracted_image(
    image_bytes: bytes,
    output_dir: Path,
    filename: str,
    min_bytes: int = 5120,
) -> Path | None:
    """Persist an extracted image to disk if it meets the minimum size threshold."""
    if not image_bytes or len(image_bytes) <= min_bytes:
        return None
    output_dir.mkdir(parents=True, exist_ok=True)
    save_path = output_dir / filename
    with open(save_path, "wb") as f:
        f.write(image_bytes)
    return save_path


def _normalize_headers(raw_headers: list) -> list[str]:
    """Clean and deduplicate column header names."""
    seen: dict[str, int] = {}
    headers: list[str] = []
    for idx, raw in enumerate(raw_headers):
        clean = re.sub(r"\s+", " ", str(raw or "")).strip() or f"col_{idx}"
        count = seen.get(clean, 0) + 1
        seen[clean] = count
        headers.append(clean if count == 1 else f"{clean}_{count}")
    return headers


def _normalize_cell(value) -> str:
    """Normalize a table cell so embedded newlines do not break Markdown rows."""
    if value is None:
        return ""
    return re.sub(r"\s+", " ", str(value)).strip()


def build_table_entry(
    rows: list[list],
    page_num: int,
    source_name: str,
    tables_dir: Path,
    csv_filename: str,
    extraction_method: str = "pdfplumber",
) -> dict | None:
    """Convert raw extracted table rows into a DataFrame, CSV artifact, and Markdown entry."""
    if not rows or len(rows) < 2:
        return None

    headers = _normalize_headers(rows[0])
    num_cols = len(headers)
    normalized_rows = []
    for row in rows[1:]:
        cleaned = [_normalize_cell(cell) for cell in row[:num_cols]]
        if len(cleaned) < num_cols:
            cleaned.extend([""] * (num_cols - len(cleaned)))
        if any(cleaned):
            normalized_rows.append(cleaned)

    if not normalized_rows:
        return None

    df = pd.DataFrame(normalized_rows, columns=headers)
    tables_dir.mkdir(parents=True, exist_ok=True)
    csv_path = tables_dir / csv_filename
    df.to_csv(csv_path, index=False, encoding="utf-8")

    try:
        markdown = df.to_markdown(index=False)
    except Exception:
        markdown = df.to_string(index=False)

    return {
        "dataframe": df,
        "page": page_num,
        "source": source_name,
        "markdown": markdown,
        "csv_path": str(csv_path),
        "extraction_method": extraction_method,
    }


def chunk_paragraphs_to_blocks(
    paragraphs: list[str],
    source_name: str,
    max_chars: int = 3000,
    extraction_method: str = "text",
    joiner: str = "\n\n",
) -> list[dict]:
    """Group non-empty paragraphs into approximate page-sized text blocks."""
    text_blocks: list[dict] = []
    current_text: list[str] = []
    page_num = 1

    for para in paragraphs:
        stripped = para.strip()
        if not stripped:
            continue
        current_text.append(stripped)
        combined = joiner.join(current_text)
        if len(combined) > max_chars:
            text_blocks.append(
                {
                    "text": combined,
                    "page": page_num,
                    "source": source_name,
                    "extraction_method": extraction_method,
                }
            )
            current_text = []
            page_num += 1

    if current_text:
        text_blocks.append(
            {
                "text": joiner.join(current_text),
                "page": page_num,
                "source": source_name,
                "extraction_method": extraction_method,
            }
        )

    return text_blocks
