# src/docling_extract/helper.py
"""通用工具函数，不涉及业务逻辑."""
import base64
import hashlib
import json
import logging
import os
import re
import tempfile
import time
from pathlib import Path
from typing import Dict, Any, List, Tuple, Optional

logger = logging.getLogger("docling_extract.helper")


# ============ File utilities ============

def file_md5(file_path: str) -> str:
    """计算文件的 MD5 哈希值."""
    path = Path(file_path)
    if path.exists():
        with open(path, "rb") as f:
            return hashlib.md5(f.read()).hexdigest()
    else:
        # Fallback: base64 of filename if file doesn't exist
        return base64.b64encode(Path(file_path).name.encode()).decode()


# ============ Image utilities ============

def image_dir_from_path(file_path: str) -> str:
    """Generate image directory name from source file content hash.

    Computes MD5 hash of the file content and uses it as directory name.
    Example: /home/user/docs/test.pdf → hash of file content
    """
    path = Path(file_path)
    if path.exists():
        with open(path, "rb") as f:
            content_hash = hashlib.md5(f.read()).hexdigest()
        return content_hash
    else:
        # Fallback to base64 of filename if file doesn't exist
        basename = Path(file_path).name
        return base64.b64encode(basename.encode()).decode()


class ImageHandler:
    """Handle saving and managing extracted images."""

    def __init__(self, output_dir: str = "."):
        self.output_dir = Path(output_dir)

    def save_embedded_image(
        self,
        image_data: bytes,
        source_path: str,
        page: int,
        index: int,
        ext: str = "png"
    ) -> str:
        """Save an embedded base64 image to disk.

        Returns the saved file path.
        """
        img_dir = self.output_dir / "images" / image_dir_from_path(source_path)
        img_dir.mkdir(parents=True, exist_ok=True)

        filename = f"p{page:04d}_{index:04d}.{ext}"
        img_path = img_dir / filename

        with open(img_path, "wb") as f:
            f.write(image_data)

        return str(img_path)

    def save_base64_image(
        self,
        base64_str: str,
        source_path: str,
        page: int,
        index: int,
        ext: str = "png"
    ) -> str:
        """Save a base64 encoded image to disk.

        Returns the saved file path.
        """
        image_data = base64.b64decode(base64_str)
        return self.save_embedded_image(image_data, source_path, page, index, ext)


def extract_base64_images(text: str, image_handler, source_path: str, page_num: int) -> Tuple[str, List[str]]:
    """从文本中提取 base64 图片并保存到 images/<hash>/ 目录.

    Args:
        text: 包含 markdown 图片语本文本
        image_handler: ImageHandler instance
        source_path: Original source path (for image directory naming)
        page_num: Page number (1-indexed)

    Returns:
        Tuple of (clean_text, list_of_saved_image_paths)
    """
    # Pattern: ![desc](data:image/png;base64,xxxxx) or similar
    pattern = r'!\[.*?\]\(data:image/[^;]+;base64,([^)]+)\)'

    image_paths = []

    for i, match in enumerate(re.finditer(pattern, text)):
        base64_data = match.group(1)
        try:
            saved_path = image_handler.save_base64_image(
                base64_str=base64_data,
                source_path=source_path,
                page=page_num,
                index=i,
                ext="png"
            )
            image_paths.append(saved_path)
            logger.debug(f"[Helper] Saved inline image to {saved_path}")
        except Exception as e:
            logger.warning(f"[Helper] Failed to decode/save inline image: {e}")

    # Remove markdown image syntax from text
    clean_text = re.sub(pattern, '', text)
    return clean_text, image_paths


# ============ API clients ============

def docling_client(page_file: str, config) -> Optional[Dict[str, Any]]:
    """发送 PDF 到 docling-serve API with retry on failure.

    Uses exponential backoff for retries on network errors and timeouts.

    Args:
        page_file: 单页 PDF 文件路径
        config: Config 对象

    Returns:
        docling-serve 返回的 document 字典，失败时返回 None
    """
    import requests

    data = {
        "convert_do_ocr": True,
        "convert_include_images": True,
        "convert_do_table_structure": True,
        "to_formats": ["md", "json"],
    }

    for attempt in range(config.max_retries):
        try:
            with open(page_file, "rb") as f:
                files = {"files": (page_file, f, "application/pdf")}
                logger.debug(
                    f"[Helper] Sending {page_file} to docling-serve: "
                    f"{config.server_url} (attempt {attempt + 1}/{config.max_retries})"
                )
                response = requests.post(
                    f"{config.server_url}/v1/convert/file",
                    files=files,
                    data=data,
                    timeout=config.server_timeout,
                )

            if response.status_code == 200:
                result = response.json()
                # Check if docling-serve actually processed the document
                if result.get("status") == "success":
                    return result
                else:
                    # Document was skipped or failed
                    errors = result.get("errors", [])
                    error_msgs = [e.get("error_message", str(e)) for e in errors]
                    logger.warning(
                        f"[Helper] docling-serve {result.get('status')} for {page_file}: {error_msgs}"
                    )
                    return None
            else:
                # HTTP errors are not retried - return immediately
                logger.warning(
                    f"[Helper] docling-serve returned {response.status_code} "
                    f"for {page_file}"
                )
                return None
        except requests.exceptions.Timeout:
            logger.warning(
                f"[Helper] Timeout accessing docling-serve for {page_file}, "
                f"attempt {attempt + 1}/{config.max_retries}"
            )
        except requests.exceptions.ConnectionError as e:
            logger.warning(
                f"[Helper] Connection error to docling-serve for {page_file}: {e}, "
                f"attempt {attempt + 1}/{config.max_retries}"
            )
        except requests.exceptions.RequestException as e:
            logger.warning(
                f"[Helper] Request error for {page_file}: {e}, "
                f"attempt {attempt + 1}/{config.max_retries}"
            )

        # Exponential backoff before retry (skip delay on last attempt)
        if attempt < config.max_retries - 1:
            delay = min(
                config.retry_backoff_base ** attempt,
                config.retry_max_delay
            )
            logger.debug(f"[Helper] Retrying in {delay:.1f} seconds...")
            time.sleep(delay)

    logger.error(f"[Helper] All {config.max_retries} attempts failed for {page_file}")
    return None


# ============ PDF utilities ============

def split_pdf_pages(pdf_path: str) -> Tuple[str, List[str]]:
    """Split PDF into individual page files.

    Args:
        pdf_path: Original PDF path

    Returns:
        Tuple of (temp_dir, list_of_page_files)
    """
    import tempfile
    import pymupdf

    doc = pymupdf.open(pdf_path)
    temp_dir = tempfile.mkdtemp(prefix="docling_page_")
    page_files = []

    for page_num in range(len(doc)):
        page_doc = pymupdf.open()
        page_doc.insert_pdf(doc, from_page=page_num, to_page=page_num)
        page_file = os.path.join(temp_dir, f"page_{page_num+1:03d}.pdf")
        page_doc.save(page_file)
        page_doc.close()
        page_files.append(page_file)

    doc.close()
    return temp_dir, page_files


def pdf_page_to_image(pdf_path: str, page_num: int) -> str:
    """Convert a PDF page to a PNG image.

    Note: The pdf_path is a single-page PDF extracted from the original,
    so we always access index 0.

    Args:
        pdf_path: Single-page PDF path
        page_num: Original page number (for filename only)

    Returns:
        Path to saved PNG image
    """
    import tempfile
    import pymupdf

    doc = pymupdf.open(pdf_path)
    page = doc[0]  # Single-page PDF, always index 0

    temp_dir = tempfile.mkdtemp(prefix="vlm_page_")
    img_path = os.path.join(temp_dir, f"page_{page_num:03d}.png")

    mat = pymupdf.Matrix(2.0, 2.0)  # 2x zoom for better quality
    pix = page.get_pixmap(matrix=mat)
    pix.save(img_path)

    doc.close()
    return img_path


def detect_pdf_type(pdf_path: str) -> str:
    """Detect if PDF is native (digital) or scanned (image-based).

    Args:
        pdf_path: PDF file path

    Returns:
        "native" if text can be extracted, "scanned" otherwise.
    """
    import pymupdf

    doc = pymupdf.open(pdf_path)
    for page in doc:
        text = page.get_text()
        if text and len(text.strip()) > 50:
            doc.close()
            return "native"
    doc.close()
    return "scanned"


def cleanup_temp_dir(temp_dir: str):
    """清理临时目录."""
    import shutil
    try:
        shutil.rmtree(temp_dir)
    except Exception:
        pass
