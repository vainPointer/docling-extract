# src/docling_extract/adapters/ppt.py
"""PPT document adapter using LibreOffice for format conversion."""
import logging
import os
import subprocess
import tempfile
from pathlib import Path
from typing import Optional

from docling_extract.adapters.base import BaseAdapter

logger = logging.getLogger("docling_extract.adapters")


class PPTAdapter(BaseAdapter):
    """Adapter for PPT documents.

    Uses LibreOffice to convert .ppt to .pptx format, then processes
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
        """Extract content from a PPT document.

        Converts .ppt to .pptx using LibreOffice, then extracts via docling.

        Returns:
            dict with 'text', 'tables', 'image_paths' keys, or None on failure
        """
        try:
            pptx_path = self._convert_ppt_to_pptx(file_path)
            if not pptx_path:
                return None

            # Process the converted pptx file using docling_client
            from docling_extract.helper import docling_client

            result = docling_client(pptx_path, config)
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
            logger.warning(f"[PPTAdapter] Failed to extract PPT: {e}")
            return None

    def _convert_ppt_to_pptx(self, ppt_path: str) -> Optional[str]:
        """Convert .ppt to .pptx using LibreOffice.

        Args:
            ppt_path: Path to the .ppt file

        Returns:
            Path to the converted .pptx file, or None on failure
        """
        ppt_path = Path(ppt_path)
        if not ppt_path.exists():
            logger.warning(f"[PPTAdapter] File not found: {ppt_path}")
            return None

        # Create temp directory for output
        temp_dir = tempfile.mkdtemp(prefix="ppt_convert_")

        try:
            # Use LibreOffice to convert
            result = subprocess.run(
                [
                    "libreoffice",
                    "--headless",
                    "--convert-to", "pptx",
                    str(ppt_path),
                    "--outdir", temp_dir
                ],
                capture_output=True,
                text=True,
                timeout=60
            )

            if result.returncode != 0:
                logger.warning(f"[PPTAdapter] LibreOffice conversion failed: {result.stderr}")
                return None

            # Find the converted file
            # LibreOffice names it with .pptx extension in output dir
            expected_name = ppt_path.stem + ".pptx"
            converted_path = Path(temp_dir) / expected_name

            if not converted_path.exists():
                # Try to find any pptx file in temp dir
                pptx_files = list(Path(temp_dir).glob("*.pptx"))
                if pptx_files:
                    converted_path = pptx_files[0]
                else:
                    logger.warning(f"[PPTAdapter] Converted file not found in {temp_dir}")
                    return None

            logger.debug(f"[PPTAdapter] Converted {ppt_path} to {converted_path}")
            return str(converted_path)

        except subprocess.TimeoutExpired:
            logger.warning(f"[PPTAdapter] LibreOffice conversion timed out for {ppt_path}")
            return None
        except Exception as e:
            logger.warning(f"[PPTAdapter] Failed to convert {ppt_path}: {e}")
            return None
