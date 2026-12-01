"""
Autocorrect Engine — Spell-check queries using offline autocorrect library.
Learns domain vocabulary from uploaded documents and skips technical acronyms.
"""

import logging
import re

logger = logging.getLogger(__name__)


class AutocorrectEngine:
    """Spell-checks user queries with domain-aware vocabulary."""

    def __init__(self):
        self._speller = None
        self._domain_words: set[str] = set()
        self._init_speller()

    def _init_speller(self):
        try:
            from autocorrect import Speller

            self._speller = Speller(lang="en")
            logger.info("Autocorrect speller initialized")
        except ImportError:
            logger.warning("autocorrect library not installed, spell-check disabled")
            self._speller = None

    def learn_from_documents(self, documents):
        """Extract unique domain words from documents."""
        for doc in documents or []:
            text = doc.page_content if hasattr(doc, "page_content") else str(doc)
            words = re.findall(r"\b[a-zA-Z]{3,}\b", text)
            self._domain_words.update(w.lower() for w in words)
        logger.info("Domain vocabulary size: %s words", len(self._domain_words))

    def correct(self, query: str) -> tuple[str, bool]:
        """
        Correct spelling in query.
        Returns: (corrected_query, was_changed)
        """
        if not self._speller or not (query or "").strip():
            return query, False

        words = query.split()
        corrected_words = []
        changed = False

        for token in words:
            match = re.match(r"^([^a-zA-Z0-9]*)([a-zA-Z0-9]+)([^a-zA-Z0-9]*)$", token)
            if not match:
                corrected_words.append(token)
                continue

            prefix, core, suffix = match.groups()
            clean = core.lower()

            if (
                clean in self._domain_words
                or len(clean) <= 2
                or core.isdigit()
                or (core.isupper() and len(core) <= 6)
            ):
                corrected_words.append(token)
                continue

            corrected = self._speller(core)
            if corrected.lower() != clean:
                corrected_words.append(f"{prefix}{corrected}{suffix}")
                changed = True
            else:
                corrected_words.append(token)

        return " ".join(corrected_words), changed
