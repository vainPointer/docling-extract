# src/docling_extract/adapters/unknown.py
"""Fallback adapter for unknown document types."""
import logging
from typing import Optional

from docling_extract.adapters.base import BaseAdapter
from docling_extract.helper import docling_client

logger = logging.getLogger("docling_extract.adapters")


class UnknownAdapter(BaseAdapter):
    """Fallback adapter for unknown or unsupported document types.

    Attempts to process the document via docling-serve using generic settings.
    Base64 image extraction is handled universally by BaseAdapter.process().
    """

    def _extract(
        self,
        file_path: str,
        config,
        image_handler,
        source_path: str,
        page_num: int
    ) -> Optional[dict]:
        """Extract content using generic docling-serve call.

        Returns text with markdown image syntax intact (base64 extraction
        is handled universally by BaseAdapter.process()).

        Returns:
            dict with 'text', 'tables', 'image_paths' keys, or None on failure
        """
        # Use generic docling-serve call
        result = docling_client(file_path, config)
        if result is None:
            return None

        doc = result.get("document", {})
        if not doc:
            return None

        text = doc.get("md_content") or doc.get("text_content") or ""

        tables = []
        json_content = doc.get("json_content", {})
        if json_content and isinstance(json_content, dict):
            tables = json_content.get("tables", [])

        return {
            "text": text,
            "tables": tables,
            "image_paths": []
        }
