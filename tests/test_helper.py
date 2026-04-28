# tests/test_helper.py
"""Tests for helper functions."""
import base64
import os
import pytest
import tempfile
from pathlib import Path
from unittest.mock import patch, MagicMock

from docling_extract.helper import (
    file_md5,
    image_dir_from_path,
    ImageHandler,
    extract_base64_images,
    detect_pdf_type,
    cleanup_temp_dir,
    docling_client,
)


class TestFileMd5:
    def test_md5_returns_hex_string(self, tmp_path):
        """Test that file_md5 returns a 32-char hex string."""
        test_file = tmp_path / "test.txt"
        test_file.write_bytes(b"hello world")

        result = file_md5(str(test_file))

        assert len(result) == 32
        assert all(c in "0123456789abcdef" for c in result)

    def test_md5_same_content_same_hash(self, tmp_path):
        """Test that same content produces same hash."""
        file1 = tmp_path / "file1.txt"
        file2 = tmp_path / "file2.txt"
        file1.write_bytes(b"hello world")
        file2.write_bytes(b"hello world")

        assert file_md5(str(file1)) == file_md5(str(file2))

    def test_md5_different_content_different_hash(self, tmp_path):
        """Test that different content produces different hash."""
        file1 = tmp_path / "file1.txt"
        file2 = tmp_path / "file2.txt"
        file1.write_bytes(b"hello world")
        file2.write_bytes(b"hello world!")

        assert file_md5(str(file1)) != file_md5(str(file2))


class TestImageHandler:
    def test_save_base64_image(self, tmp_path):
        """Test saving a base64 encoded PNG image."""
        # 1x1 transparent PNG in base64
        png_base64 = "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=="

        handler = ImageHandler(output_dir=str(tmp_path))
        saved_path = handler.save_base64_image(
            base64_str=png_base64,
            source_path="/fake/source.pdf",
            page=1,
            index=0,
            ext="png"
        )

        assert Path(saved_path).exists()
        assert Path(saved_path).suffix == ".png"

    def test_image_directory_structure(self, tmp_path):
        """Test that images are saved in correct directory structure."""
        png_base64 = "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=="

        handler = ImageHandler(output_dir=str(tmp_path))
        saved_path = handler.save_base64_image(
            base64_str=png_base64,
            source_path="/fake/source.pdf",
            page=1,
            index=0,
            ext="png"
        )

        # Should be in images/<hash>/p0001_0000.png
        assert "images" in saved_path
        assert "p0001_0000.png" in saved_path


class TestExtractBase64Images:
    def test_extract_and_remove_markdown_images(self):
        """Test that base64 images are extracted and markdown is removed."""
        text = 'Hello ![desc](data:image/png;base64,iVBORw0KGgo==) World'

        mock_handler = MagicMock()
        mock_handler.save_base64_image.return_value = "/images/saved.png"

        clean_text, image_paths = extract_base64_images(
            text, mock_handler, "/source.pdf", 1
        )

        assert "![desc]" not in clean_text
        assert "Hello" in clean_text
        assert "World" in clean_text
        assert len(image_paths) == 1

    def test_no_images_in_text(self):
        """Test text without images returns empty paths."""
        text = "Plain text without images"

        mock_handler = MagicMock()

        clean_text, image_paths = extract_base64_images(
            text, mock_handler, "/source.pdf", 1
        )

        assert clean_text == text
        assert image_paths == []


class TestDetectPdfType:
    def test_detect_pdf_type_returns_valid_value(self, tmp_path):
        """Test that detect_pdf_type returns a valid type string."""
        pdf_path = tmp_path / "test.pdf"
        pdf_path.write_bytes(
            b"%PDF-1.4\n"
            b"1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj\n"
            b"2 0 obj<</Type/Pages/Kids[3 0 R]/Count 1>>endobj\n"
            b"3 0 obj<</Type/Page/MediaBox[0 0 612 792]/Parent 2 0 R/Resources<<>>>>\n"
            b"BT /F1 12 Tf 100 700 Td (Hello World) Tj ET\n"
            b"trailer<</Root 1 0 R>>\n"
            b"%%EOF"
        )

        result = detect_pdf_type(str(pdf_path))
        assert result in ("native", "scanned")

    def test_empty_pdf_returns_scanned(self, tmp_path):
        """Test that an empty PDF returns 'scanned'."""
        pdf_path = tmp_path / "empty.pdf"
        pdf_path.write_bytes(
            b"%PDF-1.4\n"
            b"1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj\n"
            b"2 0 obj<</Type/Pages/Kids[3 0 R]/Count 1>>endobj\n"
            b"3 0 obj<</Type/Page/MediaBox[0 0 612 792]/Parent 2 0 R/Resources<<>>>>\n"
            b"trailer<</Root 1 0 R>>\n"
            b"%%EOF"
        )

        result = detect_pdf_type(str(pdf_path))
        assert result == "scanned"


class TestCleanupTempDir:
    def test_removes_directory(self, tmp_path):
        """Test that temp directory is removed."""
        temp_dir = tempfile.mkdtemp(prefix="docling_page_")
        temp_file = Path(temp_dir) / "test.txt"
        temp_file.write_text("test")

        assert Path(temp_dir).exists()

        cleanup_temp_dir(temp_dir)

        assert not Path(temp_dir).exists()

    def test_nonexistent_dir_does_not_crash(self):
        """Test that removing non-existent dir doesn't raise."""
        cleanup_temp_dir("/nonexistent/path/12345")


class TestDoclingClient:
    """Tests for docling_client with retry logic."""

    def test_success_returns_result(self, tmp_path, monkeypatch):
        """Test that successful call returns parsed JSON."""
        import requests

        pdf_file = tmp_path / "page.pdf"
        pdf_file.write_bytes(b"%PDF-1.4 test content")

        mock_config = MagicMock()
        mock_config.server_url = "http://localhost:5001"
        mock_config.server_timeout = 60
        mock_config.max_retries = 3
        mock_config.retry_backoff_base = 2
        mock_config.retry_max_delay = 30

        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"status": "success", "document": {"md_content": "test"}}

        with patch("requests.post", return_value=mock_response):
            result = docling_client(str(pdf_file), mock_config)

        assert result == {"status": "success", "document": {"md_content": "test"}}

    def test_retries_on_connection_error(self, tmp_path, monkeypatch):
        """Test that connection errors trigger retry."""
        import requests

        pdf_file = tmp_path / "page.pdf"
        pdf_file.write_bytes(b"%PDF-1.4 test content")

        mock_config = MagicMock()
        mock_config.server_url = "http://localhost:5001"
        mock_config.server_timeout = 60
        mock_config.max_retries = 3
        mock_config.retry_backoff_base = 2
        mock_config.retry_max_delay = 30

        # Fail twice, then succeed
        mock_response_fail = MagicMock()
        mock_response_fail.status_code = 500

        mock_response_success = MagicMock()
        mock_response_success.status_code = 200
        mock_response_success.json.return_value = {"status": "success", "document": {"md_content": "test"}}

        call_count = 0

        def mock_post(*args, **kwargs):
            nonlocal call_count
            call_count += 1
            if call_count < 3:
                raise requests.exceptions.ConnectionError("Connection refused")
            return mock_response_success

        with patch("requests.post", side_effect=mock_post):
            with patch("docling_extract.helper.time.sleep"):  # Skip delays
                result = docling_client(str(pdf_file), mock_config)

        assert result == {"status": "success", "document": {"md_content": "test"}}
        assert call_count == 3

    def test_retries_on_timeout(self, tmp_path, monkeypatch):
        """Test that timeout triggers retry."""
        import requests

        pdf_file = tmp_path / "page.pdf"
        pdf_file.write_bytes(b"%PDF-1.4 test content")

        mock_config = MagicMock()
        mock_config.server_url = "http://localhost:5001"
        mock_config.server_timeout = 60
        mock_config.max_retries = 3
        mock_config.retry_backoff_base = 2
        mock_config.retry_max_delay = 30

        call_count = 0

        def mock_post(*args, **kwargs):
            nonlocal call_count
            call_count += 1
            if call_count < 3:
                raise requests.exceptions.Timeout("Request timed out")
            response = MagicMock()
            response.status_code = 200
            response.json.return_value = {"status": "success", "document": {"md_content": "test"}}
            return response

        with patch("requests.post", side_effect=mock_post):
            with patch("docling_extract.helper.time.sleep"):  # Skip delays
                result = docling_client(str(pdf_file), mock_config)

        assert result == {"status": "success", "document": {"md_content": "test"}}
        assert call_count == 3

    def test_returns_none_after_all_retries_fail(self, tmp_path):
        """Test that all retries exhausted returns None."""
        import requests

        pdf_file = tmp_path / "page.pdf"
        pdf_file.write_bytes(b"%PDF-1.4 test content")

        mock_config = MagicMock()
        mock_config.server_url = "http://localhost:5001"
        mock_config.server_timeout = 60
        mock_config.max_retries = 3
        mock_config.retry_backoff_base = 2
        mock_config.retry_max_delay = 30

        with patch("requests.post") as mock_post:
            mock_post.side_effect = requests.exceptions.ConnectionError("Failed")
            with patch("docling_extract.helper.time.sleep"):  # Skip delays
                result = docling_client(str(pdf_file), mock_config)

        assert result is None
        assert mock_post.call_count == 3

    def test_non_200_response_returns_none(self, tmp_path):
        """Test that non-200 response does not retry."""
        import requests

        pdf_file = tmp_path / "page.pdf"
        pdf_file.write_bytes(b"%PDF-1.4 test content")

        mock_config = MagicMock()
        mock_config.server_url = "http://localhost:5001"
        mock_config.server_timeout = 60
        mock_config.max_retries = 3
        mock_config.retry_backoff_base = 2
        mock_config.retry_max_delay = 30

        mock_response = MagicMock()
        mock_response.status_code = 500

        with patch("requests.post", return_value=mock_response):
            with patch("docling_extract.helper.time.sleep") as mock_sleep:
                result = docling_client(str(pdf_file), mock_config)

        assert result is None
        # Should not retry on HTTP error
        mock_sleep.assert_not_called()
