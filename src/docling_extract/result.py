# src/docling_extract/result.py
"""Unified result data structures for document extraction."""
from dataclasses import dataclass, field
from typing import List, Dict, Any


@dataclass
class ImageResult:
    """Image extraction result."""
    path: str
    page: int
    index: int
    description: str = ""

    def to_dict(self) -> dict:
        return {
            "path": self.path,
            "page": self.page,
            "index": self.index,
            "description": self.description,
        }


@dataclass
class PageResult:
    """Result for a single page."""
    page: int
    text: str
    tables: List[Dict[str, Any]] = field(default_factory=list)
    images: List[ImageResult] = field(default_factory=list)
    files: List[Dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "page": self.page,
            "text": self.text,
            "tables": self.tables,
            "images": [img.to_dict() for img in self.images],
            "files": self.files,
        }


@dataclass
class ExtractionResult:
    """Final extraction result combining all pages."""
    source: str
    doc_type: str = "pdf"
    pages: List[PageResult] = field(default_factory=list)

    def to_dict(self) -> dict:
        text_parts = []
        for p in self.pages:
            if p.text:
                text_parts.append(f"## Page {p.page}\n\n{p.text}")

        all_tables = []
        for p in self.pages:
            all_tables.extend(p.tables)

        all_images = []
        image_index = 0
        for p in self.pages:
            for img in p.images:
                all_images.append({
                    "path": img.path,
                    "page": img.page,
                    "index": image_index,
                    "description": img.description,
                })
                image_index += 1

        all_files = []
        for p in self.pages:
            all_files.extend(p.files)

        return {
            "doc_type": self.doc_type,
            "source": self.source,
            "text": "\n\n---\n\n".join(text_parts),
            "tables": all_tables,
            "images": all_images,
            "files": all_files,
        }
