# src/docling_extract/adapters/base.py
"""Base adapter for document processing."""
import logging
from abc import ABC, abstractmethod
from typing import Optional

from docling_extract.result import PageResult, ImageResult

logger = logging.getLogger("docling_extract.adapters")


class BaseAdapter(ABC):
    """Abstract base class for document adapters.

    Subclasses must implement _extract() to provide document-specific
    extraction logic. The process() method provides a uniform workflow:
    extract -> extract base64 images.
    """

    def process(
        self,
        file_path: str,
        config,
        image_handler,
        source_path: str = None,
        page_num: int = 1,
        **kwargs
    ) -> PageResult:
        """Process a document page through extraction -> base64 extract.

        Args:
            file_path: Path to the document (or page file for PDF)
            config: Config object
            image_handler: ImageHandler instance for saving images
            source_path: Original document path (for image directory naming)
            page_num: Page number (1-indexed)
            **kwargs: Additional adapter-specific arguments

        Returns:
            PageResult with extraction results
        """
        from docling_extract.helper import extract_base64_images

        source_path = source_path or file_path

        # Try adapter-specific extraction first
        try:
            docling_result = self._extract(
                file_path, config, image_handler,
                source_path, page_num,
                **kwargs
            )
        except Exception as e:
            logger.warning(f"[BaseAdapter] Extraction failed: {e}")
            return PageResult(page=page_num, text="", tables=[], images=[], files=[])

        if docling_result is None:
            logger.debug(f"[BaseAdapter] _extract returned None")
            return PageResult(page=page_num, text="", tables=[], images=[], files=[])

        text = docling_result.get("text", "")
        tables = docling_result.get("tables", [])
        image_paths = list(docling_result.get("image_paths", []))
        files = docling_result.get("files", [])

        # Extract and save any inline base64 images from text (universal for all formats)
        clean_text, inline_image_paths = extract_base64_images(
            text, image_handler, source_path, page_num
        )
        text = clean_text
        image_paths = image_paths + inline_image_paths

        return PageResult(
            page=page_num,
            text=text,
            tables=tables,
            images=[
                ImageResult(path=p, page=page_num, index=i)
                for i, p in enumerate(image_paths)
            ],
            files=files,
        )

    @abstractmethod
    def _extract(
        self,
        file_path: str,
        config,
        image_handler,
        source_path: str,
        page_num: int,
        **kwargs
    ) -> Optional[dict]:
        """Extract content from document.

        Subclasses implement this to provide document-specific extraction.
        Should return 'text', 'tables', 'image_paths'. Base class will handle
        inline base64 image extraction universally.

        Args:
            file_path: Path to document
            config: Config object
            image_handler: ImageHandler instance
            source_path: Original source path (for image directory naming)
            page_num: Page number (1-indexed)
            **kwargs: Additional arguments

        Returns:
            dict with 'text', 'tables', 'image_paths' keys, or None on failure
        """
        pass
