# src/docling_extract/adapters/pdf.py
"""PDF document adapter."""
import logging
from typing import Optional

from docling_extract.adapters.base import BaseAdapter
from docling_extract.helper import docling_client

logger = logging.getLogger("docling_extract.adapters")


class PDFAdapter(BaseAdapter):
    """Adapter for PDF documents."""

    def _extract(
        self,
        file_path: str,
        config,
        image_handler,
        source_path: str,
        page_num: int
    ) -> Optional[dict]:
        """Extract content from a single PDF page via docling-serve.

        Returns text with markdown image syntax intact (base64 extraction
        is handled universally by BaseAdapter.process()).

        Returns:
            dict with 'text', 'tables', 'image_paths' keys, or None on failure
        """
        # Call docling-serve
        result = docling_client(file_path, config)
        if result is None:
            return None

        # Parse docling response
        parsed = self._parse_docling_response(result)
        if parsed is None:
            return None

        text = parsed["text"]
        tables = parsed["tables"]

        # Save embedded images from docling response
        embedded_image_paths = self._save_embedded_images(
            parsed.get("images", []), source_path, page_num, image_handler
        )

        return {
            "text": text,
            "tables": tables,
            "image_paths": embedded_image_paths
        }

    def _parse_docling_response(self, result: dict) -> Optional[dict]:
        """Parse docling-serve response into text, tables, images.

        Returns text WITH markdown image syntax intact - BaseAdapter will
        extract and save base64 images universally.
        """
        doc = result.get("document", {})
        if not doc:
            return None

        # Extract text (keep markdown image syntax for universal base64 extraction)
        text = doc.get("md_content") or doc.get("text_content") or ""

        # Extract tables
        tables = []
        json_content = doc.get("json_content", {})
        if json_content and isinstance(json_content, dict):
            tables = json_content.get("tables", [])

        # Extract embedded images (base64) - these are NOT in markdown format
        images = []

        # From json_content.pictures
        if json_content and isinstance(json_content, dict):
            pictures = json_content.get("pictures", [])
            for pic in pictures:
                image_data = pic.get("image")
                if image_data:
                    if image_data.startswith("data:"):
                        image_data = image_data.split(",", 1)[1]
                    images.append({"base64": image_data})

        return {
            "text": text,
            "tables": tables,
            "images": images
        }

    def _save_embedded_images(self, images: list, source_path: str, page_num: int, image_handler) -> list:
        """Save embedded base64 images from docling response."""
        saved_paths = []

        for i, img_data in enumerate(images):
            base64_str = img_data.get("base64", "")
            if not base64_str:
                continue

            try:
                saved_path = image_handler.save_base64_image(
                    base64_str=base64_str,
                    source_path=source_path,
                    page=page_num,
                    index=i,
                    ext="png"
                )
                saved_paths.append(saved_path)
            except Exception as e:
                logger.warning(f"[PDFAdapter] Failed to save image: {e}")

        return saved_paths
