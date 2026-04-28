# src/docling_extract/adapters/doc.py
"""DOC document adapter using LibreOffice for format conversion."""
import logging
import subprocess
import tempfile
from pathlib import Path
from typing import Optional

from docling_extract.adapters.base import BaseAdapter

logger = logging.getLogger("docling_extract.adapters")


class DOCAdapter(BaseAdapter):
    """Adapter for DOC documents.

    Uses LibreOffice to convert .doc to .docx format, then processes
    the converted file via docling-serve.

    Requires LibreOffice to be installed:
    - Linux: sudo apt install libreoffice
    - macOS: brew install libreoffice
    - Windows: Download from https://www.libreoffice.org/
    """

    def _extract(
        self,
        file_path: str,
        config,
        image_handler,
        source_path: str,
        page_num: int
    ) -> Optional[dict]:
        """Extract content from a DOC document.

        Converts .doc to .docx using LibreOffice, then extracts via docling.

        Returns:
            dict with 'text', 'tables', 'image_paths' keys, or None on failure
        """
        try:
            docx_path = self._convert_doc_to_docx(file_path)
            if not docx_path:
                return None

            # Process the converted docx file using docling_client
            from docling_extract.helper import docling_client

            result = docling_client(docx_path, config)
            if result is None:
                return None

            doc = result.get("document", {})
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
        except Exception as e:
            logger.warning(f"[DOCAdapter] Failed to extract DOC: {e}")
            return None

    def _convert_doc_to_docx(self, doc_path: str) -> Optional[str]:
        """Convert .doc to .docx using LibreOffice.

        Args:
            doc_path: Path to the .doc file

        Returns:
            Path to the converted .docx file, or None on failure
        """
        doc_path = Path(doc_path)
        if not doc_path.exists():
            logger.warning(f"[DOCAdapter] File not found: {doc_path}")
            return None

        # Create temp directory for output
        temp_dir = tempfile.mkdtemp(prefix="doc_convert_")

        try:
            # Use LibreOffice to convert
            result = subprocess.run(
                [
                    "libreoffice",
                    "--headless",
                    "--convert-to", "docx",
                    str(doc_path),
                    "--outdir", temp_dir
                ],
                capture_output=True,
                text=True,
                timeout=60
            )

            if result.returncode != 0:
                logger.warning(f"[DOCAdapter] LibreOffice conversion failed: {result.stderr}")
                return None

            # Find the converted file
            expected_name = doc_path.stem + ".docx"
            converted_path = Path(temp_dir) / expected_name

            if not converted_path.exists():
                # Try to find any docx file in temp dir
                docx_files = list(Path(temp_dir).glob("*.docx"))
                if docx_files:
                    converted_path = docx_files[0]
                else:
                    logger.warning(f"[DOCAdapter] Converted file not found in {temp_dir}")
                    return None

            logger.debug(f"[DOCAdapter] Converted {doc_path} to {converted_path}")
            return str(converted_path)

        except subprocess.TimeoutExpired:
            logger.warning(f"[DOCAdapter] LibreOffice conversion timed out for {doc_path}")
            return None
        except Exception as e:
            logger.warning(f"[DOCAdapter] Failed to convert {doc_path}: {e}")
            return None
