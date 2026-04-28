# src/docling_extract/adapters/xls.py
"""XLS document adapter using LibreOffice for format conversion."""
import logging
import os
import subprocess
import tempfile
from pathlib import Path
from typing import Optional

from docling_extract.adapters.base import BaseAdapter

logger = logging.getLogger("docling_extract.adapters")


class XLSAdapter(BaseAdapter):
    """Adapter for XLS documents.

    Uses LibreOffice to convert .xls to .xlsx format, then processes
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
        """Extract content from an XLS document.

        Converts .xls to .xlsx using LibreOffice, then extracts via docling.

        Returns:
            dict with 'text', 'tables', 'image_paths' keys, or None on failure
        """
        try:
            xlsx_path = self._convert_xls_to_xlsx(file_path)
            if not xlsx_path:
                return None

            # Process the converted xlsx file using docling_client
            from docling_extract.helper import docling_client

            result = docling_client(xlsx_path, config)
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
            logger.warning(f"[XLSAdapter] Failed to extract XLS: {e}")
            return None

    def _convert_xls_to_xlsx(self, xls_path: str) -> Optional[str]:
        """Convert .xls to .xlsx using LibreOffice.

        Args:
            xls_path: Path to the .xls file

        Returns:
            Path to the converted .xlsx file, or None on failure
        """
        xls_path = Path(xls_path)
        if not xls_path.exists():
            logger.warning(f"[XLSAdapter] File not found: {xls_path}")
            return None

        # Create temp directory for output
        temp_dir = tempfile.mkdtemp(prefix="xls_convert_")

        try:
            # Use LibreOffice to convert
            result = subprocess.run(
                [
                    "libreoffice",
                    "--headless",
                    "--convert-to", "xlsx",
                    str(xls_path),
                    "--outdir", temp_dir
                ],
                capture_output=True,
                text=True,
                timeout=60
            )

            if result.returncode != 0:
                logger.warning(f"[XLSAdapter] LibreOffice conversion failed: {result.stderr}")
                return None

            # Find the converted file
            expected_name = xls_path.stem + ".xlsx"
            converted_path = Path(temp_dir) / expected_name

            if not converted_path.exists():
                # Try to find any xlsx file in temp dir
                xlsx_files = list(Path(temp_dir).glob("*.xlsx"))
                if xlsx_files:
                    converted_path = xlsx_files[0]
                else:
                    logger.warning(f"[XLSAdapter] Converted file not found in {temp_dir}")
                    return None

            logger.debug(f"[XLSAdapter] Converted {xls_path} to {converted_path}")
            return str(converted_path)

        except subprocess.TimeoutExpired:
            logger.warning(f"[XLSAdapter] LibreOffice conversion timed out for {xls_path}")
            return None
        except Exception as e:
            logger.warning(f"[XLSAdapter] Failed to convert {xls_path}: {e}")
            return None
