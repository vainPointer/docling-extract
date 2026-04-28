# src/docling_extract/adapters/eml.py
"""EML email document adapter."""
import logging
import os
from email.parser import Parser
from email.header import decode_header
from email.utils import parsedate_to_datetime
from pathlib import Path
from typing import Optional

from docling_extract.adapters.base import BaseAdapter

logger = logging.getLogger("docling_extract.adapters")


class EMLAdapter(BaseAdapter):
    """Adapter for EML email documents."""

    def _extract(
        self,
        file_path: str,
        config,
        image_handler,
        source_path: str,
        page_num: int
    ) -> Optional[dict]:
        """Extract content from an EML email file.

        Extracts email headers, body text, and attachments.

        Returns:
            dict with 'text', 'tables', 'image_paths' keys, or None on failure
        """
        try:
            with open(file_path, "r", encoding="utf-8", errors="replace") as f:
                msg = Parser().parse(f)
        except Exception as e:
            logger.warning(f"[EMLAdapter] Failed to parse EML: {e}")
            return None

        # Extract headers
        headers = self._extract_headers(msg)

        # Extract body text
        text = self._extract_body(msg)

        # Combine headers and body
        full_text = self._format_email_text(headers, text)

        # Extract attachments
        attachments = self._extract_attachments(msg, file_path)

        return {
            "text": full_text,
            "tables": [],
            "files": attachments,
            "image_paths": []
        }

    def _extract_headers(self, msg) -> dict:
        """Extract email headers."""
        headers = {}
        for key in ["From", "To", "Cc", "Subject", "Date"]:
            value = msg[key]
            if value:
                # Decode RFC 2047 encoded words
                decoded = self._decode_header_value(value)
                headers[key] = decoded
        return headers

    def _decode_header_value(self, value: str) -> str:
        """Decode RFC 2047 encoded header values."""
        decoded_parts = []
        for part, charset in decode_header(value):
            if isinstance(part, bytes):
                charset = charset or "utf-8"
                try:
                    decoded_parts.append(part.decode(charset, errors="replace"))
                except (LookupError, UnicodeDecodeError):
                    decoded_parts.append(part.decode("utf-8", errors="replace"))
            else:
                decoded_parts.append(part)
        return " ".join(decoded_parts)

    def _extract_body(self, msg) -> str:
        """Extract email body text."""
        import base64
        # Walk through all parts and collect text/plain content
        text_parts = []
        for part in msg.walk():
            content_type = part.get_content_type()
            if content_type == "text/plain":
                try:
                    encoding = part.get("Content-Transfer-Encoding", "").lower()
                    payload = part.get_payload()

                    if payload:
                        if isinstance(payload, list):
                            # Multi-part, join them
                            text_parts.append("\n".join(str(p) for p in payload))
                        elif encoding == "base64":
                            # Decode base64
                            try:
                                decoded = base64.b64decode(payload)
                                charset = part.get_content_charset() or "utf-8"
                                text_parts.append(decoded.decode(charset, errors="replace"))
                            except Exception:
                                text_parts.append(payload)
                        else:
                            text_parts.append(str(payload))
                except Exception:
                    pass

        return "\n".join(text_parts).strip() if text_parts else ""

    def _format_email_text(self, headers: dict, body: str) -> str:
        """Format headers and body into a single text."""
        lines = []
        for key in ["From", "To", "Cc", "Subject", "Date"]:
            if key in headers:
                lines.append(f"{key}: {headers[key]}")
        lines.append("")
        lines.append(body)
        return "\n".join(lines)

    def _extract_attachments(self, msg, eml_file_path: str) -> list:
        """Extract and save attachments from email.

        Saves attachments to {eml_file_path}.resource/ directory.

        Returns:
            List of attachment info dicts
        """
        attachments = []
        eml_path = Path(eml_file_path)
        resource_dir = eml_path.parent / f"{eml_path.stem}.eml.resource"

        for part in msg.walk():
            content_disposition = part.get("Content-Disposition", "")
            if "attachment" in content_disposition:
                filename = part.get_filename()
                if not filename:
                    continue

                # Decode filename if needed
                filename = self._decode_header_value(filename)

                # Decode payload
                payload = part.get_payload(decode=True)
                if payload is None:
                    continue

                # Save to resource directory
                try:
                    resource_dir.mkdir(parents=True, exist_ok=True)
                    file_path = resource_dir / filename
                    with open(file_path, "wb") as f:
                        f.write(payload)
                    logger.debug(f"[EMLAdapter] Saved attachment: {file_path}")

                    attachments.append({
                        "filename": filename,
                        "path": str(file_path),
                        "size": len(payload),
                    })
                except Exception as e:
                    logger.warning(f"[EMLAdapter] Failed to save attachment {filename}: {e}")

        return attachments
