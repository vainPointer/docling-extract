# src/docling_extract/__init__.py
"""docling-extract: document extraction tool via docling-serve."""
from docling_extract.config import Config
from docling_extract.result import PageResult, ExtractionResult, ImageResult

__all__ = ["Config", "PageResult", "ExtractionResult", "ImageResult"]
__version__ = "0.2.0"