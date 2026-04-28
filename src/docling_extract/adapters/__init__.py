# src/docling_extract/adapters/__init__.py
from .base import BaseAdapter
from .pdf import PDFAdapter
from .eml import EMLAdapter
from .ppt import PPTAdapter
from .xls import XLSAdapter
from .doc import DOCAdapter
from .unknown import UnknownAdapter

__all__ = ["BaseAdapter", "PDFAdapter", "EMLAdapter", "PPTAdapter", "XLSAdapter", "DOCAdapter", "UnknownAdapter"]
