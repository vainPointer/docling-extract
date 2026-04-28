# docling-extract

Document extraction tool via docling-serve.

## Installation

```bash
# Install dependencies
pip install -r requirements.txt

# Install CLI tool (editable mode)
pip install -e .

# Or install from PyPI
pip install docling-extract
```

## Prerequisites

Start docling-serve:

```bash
DOCLING_SERVE_MAX_SYNC_WAIT=300 docling-serve run --host 0.0.0.0 --port 5001
```

## Configuration

Edit `.env` file:

```bash
DOCRING_SERVER_URL=http://127.0.0.1:5001
DOCRING_SERVER_TIMEOUT=600
DOCRING_MAX_WORKERS=3
```

## Usage

```bash
# Basic usage
docling-extract document.pdf

# Output to file
docling-extract document.pdf -o output.json

# Specify output directory for images
docling-extract document.pdf -d ./output

# Override max workers
docling-extract document.pdf --max-workers=5
```

## Output Format

```json
{
  "doc_type": "pdf",
  "source": "document.pdf",
  "text": "...",
  "tables": [...],
  "images": [
    {
      "path": "images/<hash>/p0001_0000.png",
      "page": 1,
      "index": 0,
      "description": ""
    }
  ]
}
```

## Architecture

```
Input file → Detect type → PDF: split pages
                              ↓
                   Parallel docling-serve extraction
                              ↓
                   Extract & save base64 images
                              ↓
                   Merge results → JSON output
```

Images are saved to `images/<file_hash>/p<page>_<index>.png`.
