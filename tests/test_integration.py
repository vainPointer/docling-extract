# tests/test_integration.py
"""Integration tests using real docling-serve service.

Requires docling-serve running at DOCRING_SERVER_URL (default: http://127.0.0.1:5001)
"""
import os
import pytest
from pathlib import Path

from docling_extract.config import Config
from docling_extract.pipeline import process_document


class TestIntegration:
    """Integration tests against running docling-serve."""

    @pytest.fixture
    def pdf_path(self):
        """Path to test PDF file."""
        return str(Path(__file__).parent.parent / "raw" / "pdf" / "tavily.pdf")

    @pytest.fixture
    def config(self):
        """Config for integration tests."""
        return Config()

    def test_process_document_returns_extraction_result(self, pdf_path, config):
        """Test that process_document returns valid ExtractionResult."""
        result = process_document(
            file_path=pdf_path,
            config=config,
            output_dir=".",
        )

        assert result is not None
        assert result.source == pdf_path
        assert result.doc_type == "pdf"
        assert len(result.pages) > 0

    def test_process_document_extracts_text(self, pdf_path, config):
        """Test that text is extracted from PDF."""
        result = process_document(
            file_path=pdf_path,
            config=config,
            output_dir=".",
        )

        full_text = result.to_dict()["text"]
        assert len(full_text) > 0

    def test_process_document_returns_tables(self, pdf_path, config):
        """Test that tables are extracted from PDF."""
        result = process_document(
            file_path=pdf_path,
            config=config,
            output_dir=".",
        )

        tables = result.to_dict()["tables"]
        assert isinstance(tables, list)

    def test_process_single_page_pdf(self, config):
        """Test processing single-page PDF."""
        pdf_path = str(Path(__file__).parent.parent / "raw" / "pdf" / "w3c-test.pdf")

        if not os.path.exists(pdf_path):
            pytest.skip(f"Test PDF not found: {pdf_path}")

        result = process_document(
            file_path=pdf_path,
            config=config,
            output_dir=".",
        )

        assert result.doc_type == "pdf"
        assert result.source == pdf_path
