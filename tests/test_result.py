# tests/test_result.py
"""Tests for result data structures."""
import pytest
from docling_extract.result import ImageResult, PageResult, ExtractionResult


class TestImageResult:
    def test_to_dict(self):
        img = ImageResult(path="/images/test.png", page=1, index=0)
        result = img.to_dict()
        assert result == {
            "path": "/images/test.png",
            "page": 1,
            "index": 0,
            "description": "",
        }

    def test_with_description(self):
        img = ImageResult(
            path="/images/test.png", page=1, index=0, description="test image"
        )
        assert img.description == "test image"


class TestPageResult:
    def test_to_dict_empty(self):
        page = PageResult(page=1, text="", tables=[], images=[], files=[])
        result = page.to_dict()
        assert result == {
            "page": 1,
            "text": "",
            "tables": [],
            "images": [],
            "files": [],
        }

    def test_to_dict_with_content(self):
        img = ImageResult(path="/images/p0001_0000.png", page=1, index=0)
        page = PageResult(
            page=1,
            text="Hello World",
            tables=[{"table": "data"}],
            images=[img],
        )
        result = page.to_dict()
        assert result["page"] == 1
        assert result["text"] == "Hello World"
        assert result["tables"] == [{"table": "data"}]
        assert len(result["images"]) == 1


class TestExtractionResult:
    def test_to_dict_empty(self):
        result = ExtractionResult(source="test.pdf", doc_type="pdf", pages=[])
        output = result.to_dict()
        assert output["doc_type"] == "pdf"
        assert output["source"] == "test.pdf"
        assert output["text"] == ""
        assert output["tables"] == []
        assert output["images"] == []

    def test_to_dict_merges_pages(self):
        page1 = PageResult(page=1, text="Page 1 content", tables=[], images=[])
        page2 = PageResult(page=2, text="Page 2 content", tables=[], images=[])

        result = ExtractionResult(
            source="test.pdf", doc_type="pdf", pages=[page1, page2]
        )
        output = result.to_dict()

        assert "## Page 1" in output["text"]
        assert "## Page 2" in output["text"]
        assert "Page 1 content" in output["text"]
        assert "Page 2 content" in output["text"]

    def test_to_dict_images_have_global_index(self):
        img1 = ImageResult(path="/images/p0001_0000.png", page=1, index=0)
        img2 = ImageResult(path="/images/p0001_0001.png", page=1, index=1)
        page1 = PageResult(page=1, text="", tables=[], images=[img1, img2])

        result = ExtractionResult(source="test.pdf", doc_type="pdf", pages=[page1])
        output = result.to_dict()

        assert output["images"][0]["index"] == 0
        assert output["images"][1]["index"] == 1
