# tests/test_eml_adapter.py
"""Tests for EML email adapter."""
import os
import pytest
from pathlib import Path
from unittest.mock import MagicMock

from docling_extract.adapters.eml import EMLAdapter


class TestEMLAdapter:
    """Tests for EMLAdapter."""

    @pytest.fixture
    def eml_path(self):
        """Path to test EML file."""
        return str(Path(__file__).parent.parent / "raw" / "eml" / "test-email.eml")

    @pytest.fixture
    def adapter(self):
        """EMLAdapter instance."""
        return EMLAdapter()

    @pytest.fixture
    def mock_config(self):
        """Mock config object."""
        config = MagicMock()
        config.server_url = "http://localhost:5001"
        config.server_timeout = 60
        return config

    @pytest.fixture
    def mock_image_handler(self):
        """Mock image handler."""
        return MagicMock()

    def test_extract_returns_dict(self, adapter, eml_path, mock_config, mock_image_handler):
        """Test that _extract returns a dict."""
        result = adapter._extract(
            file_path=eml_path,
            config=mock_config,
            image_handler=mock_image_handler,
            source_path=eml_path,
            page_num=1,
        )

        assert result is not None
        assert isinstance(result, dict)
        assert "text" in result
        assert "tables" in result
        assert "image_paths" in result

    def test_extract_contains_headers(self, adapter, eml_path, mock_config, mock_image_handler):
        """Test that extracted text contains email headers."""
        result = adapter._extract(
            file_path=eml_path,
            config=mock_config,
            image_handler=mock_image_handler,
            source_path=eml_path,
            page_num=1,
        )

        text = result["text"]
        assert "zhangsan@example.com" in text
        assert "lisi@example.com" in text
        assert "测试邮件" in text

    def test_extract_contains_body(self, adapter, eml_path, mock_config, mock_image_handler):
        """Test that extracted text contains email body."""
        result = adapter._extract(
            file_path=eml_path,
            config=mock_config,
            image_handler=mock_image_handler,
            source_path=eml_path,
            page_num=1,
        )

        text = result["text"]
        assert "请查收附件中的项目进度报告" in text
        assert "本周完成的工作" in text

    def test_extract_no_images(self, adapter, eml_path, mock_config, mock_image_handler):
        """Test that EML returns empty image_paths."""
        result = adapter._extract(
            file_path=eml_path,
            config=mock_config,
            image_handler=mock_image_handler,
            source_path=eml_path,
            page_num=1,
        )

        assert result["image_paths"] == []

    def test_extract_invalid_file_returns_none(self, adapter, mock_config, mock_image_handler):
        """Test that invalid file returns None."""
        result = adapter._extract(
            file_path="/nonexistent/file.eml",
            config=mock_config,
            image_handler=mock_image_handler,
            source_path="/nonexistent/file.eml",
            page_num=1,
        )

        assert result is None

    def test_extract_attachments_list(self, adapter, eml_path, mock_config, mock_image_handler):
        """Test that attachments are listed in files."""
        result = adapter._extract(
            file_path=eml_path,
            config=mock_config,
            image_handler=mock_image_handler,
            source_path=eml_path,
            page_num=1,
        )

        # The test email has no actual attachments
        # Files should be a list (may be empty)
        assert isinstance(result["files"], list)

    def test_process_method(self, adapter, eml_path, mock_config, mock_image_handler):
        """Test the process method returns PageResult."""
        result = adapter.process(
            file_path=eml_path,
            config=mock_config,
            image_handler=mock_image_handler,
            source_path=eml_path,
            page_num=1,
        )

        assert result is not None
        assert result.page == 1
        assert len(result.text) > 0

    def test_extract_with_attachment(self, adapter, mock_config, mock_image_handler):
        """Test that attachments are extracted and saved."""
        eml_path = str(Path(__file__).parent.parent / "raw" / "eml" / "test-email-with-attachment.eml")
        if not Path(eml_path).exists():
            pytest.skip(f"Test EML with attachment not found: {eml_path}")

        result = adapter._extract(
            file_path=eml_path,
            config=mock_config,
            image_handler=mock_image_handler,
            source_path=eml_path,
            page_num=1,
        )

        assert result is not None
        assert len(result["files"]) > 0
        # Check attachment info
        attachment = result["files"][0]
        assert attachment["filename"] == "tavily.pdf"
        assert "size" in attachment
        # Check file was saved
        assert Path(attachment["path"]).exists()
