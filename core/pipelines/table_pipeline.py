"""
Table Pipeline — Convert extracted tables to text and optionally enrich with Google AI Mode.
"""

import logging

from langchain_core.documents import Document

from config.settings import CONTENT_TYPE_TABLE

logger = logging.getLogger(__name__)


class TablePipeline:
    """Processes extracted tables into LangChain Documents."""

    def __init__(self, api_key=""):
        self.api_key = api_key

    def process(self, table_data_list, source_file="unknown"):
        """
        Process table data into LangChain Documents.

        Converts tables to markdown text, optionally enriched with
        Google AI Mode API interpretation.
        """
        if not table_data_list:
            return []

        documents = []
        ai_mode_api = None

        if self.api_key:
            try:
                from utils.google_ai_mode_api import GoogleAIModeAPI

                ai_mode_api = GoogleAIModeAPI(self.api_key)
            except Exception as exc:
                logger.warning("Could not initialize Google AI Mode API: %s", exc)

        for tbl_info in table_data_list:
            df = tbl_info["dataframe"]
            page_num = tbl_info["page"]
            markdown = tbl_info.get("markdown", "")
            method = tbl_info.get("extraction_method", "pdfplumber")

            base_text = self._table_to_text(df, markdown)

            ai_interpretation = ""
            if ai_mode_api and markdown:
                try:
                    ai_interpretation = ai_mode_api.interpret_table(markdown)
                    method = f"{method}+google_ai_mode"
                except Exception as exc:
                    logger.warning("Google AI Mode table interpretation failed: %s", exc)

            full_text = base_text
            if ai_interpretation and not ai_interpretation.startswith("Table interpretation failed"):
                full_text += f"\n\nAI Interpretation:\n{ai_interpretation}"

            if full_text.strip():
                doc = Document(
                    page_content=full_text.strip(),
                    metadata={
                        "source": source_file,
                        "page": page_num,
                        "content_type": CONTENT_TYPE_TABLE,
                        "chunk_index": 0,
                        "extraction_method": method,
                        "csv_path": tbl_info.get("csv_path", ""),
                    },
                )
                documents.append(doc)

        logger.info(
            "Table pipeline produced %s chunks from %s tables",
            len(documents),
            len(table_data_list),
        )
        return documents

    def _table_to_text(self, df, markdown=""):
        """Convert DataFrame to descriptive natural language text."""
        try:
            num_rows = len(df)
            num_cols = len(df.columns)
            col_names = ", ".join(str(c) for c in df.columns)

            text = f"[Table with {num_rows} rows and {num_cols} columns]\n"
            text += f"Columns: {col_names}\n\n"
            text += markdown if markdown else df.to_string(index=False)
            return text
        except Exception as exc:
            logger.warning("Table to text conversion error: %s", exc)
            return str(df) if df is not None else "Table data unavailable."
