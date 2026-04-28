# src/docling_extract/pipeline.py
"""Document processing pipeline."""
import concurrent.futures
import logging
from pathlib import Path
from typing import List, Optional

from docling_extract.adapters import PDFAdapter, EMLAdapter, PPTAdapter, XLSAdapter, DOCAdapter, UnknownAdapter
from docling_extract.config import Config
from docling_extract.helper import (
    detect_pdf_type,
    split_pdf_pages,
    cleanup_temp_dir,
    ImageHandler,
)
from docling_extract.result import PageResult, ExtractionResult, ImageResult

logger = logging.getLogger("docling_extract.pipeline")


def process_document(
    file_path: str,
    config: Config,
    output_dir: str = ".",
    max_workers: int = None
) -> ExtractionResult:
    """Process a document through the extraction pipeline.

    Args:
        file_path: Path to document
        config: Config object
        output_dir: Directory to save extracted images
        max_workers: Max parallel workers

    Returns:
        ExtractionResult with merged results from all pages
    """
    if max_workers is None:
        max_workers = config.max_workers

    # Detect PDF type and select adapter
    suffix = Path(file_path).suffix.lower()
    if suffix == ".pdf":
        adapter = PDFAdapter()
        pdf_type = detect_pdf_type(file_path)
        logger.info(f"PDF type: {pdf_type}")
    elif suffix == ".eml":
        adapter = EMLAdapter()
        pdf_type = "eml"
        logger.info("Processing EML email document")
    elif suffix == ".ppt":
        adapter = PPTAdapter()
        pdf_type = "ppt"
        logger.info("Processing PPT document via LibreOffice conversion")
    elif suffix == ".xls":
        adapter = XLSAdapter()
        pdf_type = "xls"
        logger.info("Processing XLS document via LibreOffice conversion")
    elif suffix == ".doc":
        adapter = DOCAdapter()
        pdf_type = "doc"
        logger.info("Processing DOC document via LibreOffice conversion")
    else:
        adapter = UnknownAdapter()
        pdf_type = "unknown"

    # For PDF, we need to handle page-by-page processing
    if suffix == ".pdf":
        return _process_pdf(
            file_path, config, adapter, output_dir,
            max_workers
        )
    else:
        return _process_single(
            file_path, config, adapter, output_dir
        )


def _process_pdf(
    file_path: str,
    config: Config,
    adapter,
    output_dir: str,
    max_workers: int
) -> ExtractionResult:
    """Process a multi-page PDF: batch extract via docling, save images."""
    temp_dir, page_files = split_pdf_pages(file_path)

    try:
        image_handler = ImageHandler(output_dir=output_dir)

        logger.info(f"Split into {len(page_files)} pages, processing with {max_workers} workers")

        # Extract all pages in parallel
        results = _batch_extract(
            page_files, file_path, config, adapter, image_handler, max_workers
        )

        return _merge_results(results, file_path)

    finally:
        cleanup_temp_dir(temp_dir)


def _batch_extract(
    page_files: List[str],
    source_path: str,
    config: Config,
    adapter,
    image_handler: ImageHandler,
    max_workers: int
) -> List[PageResult]:
    """Extract all pages with docling in parallel."""
    results: List[PageResult] = [None] * len(page_files)

    with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = {}
        for i, pf in enumerate(page_files):
            page_num = int(Path(pf).stem.split("_")[1])
            future = executor.submit(
                _extract_page,
                page_file=pf,
                source_path=source_path,
                page_num=page_num,
                config=config,
                adapter=adapter,
                image_handler=image_handler
            )
            futures[future] = (i, pf)

        for future in concurrent.futures.as_completed(futures):
            i, pf = futures[future]
            try:
                result = future.result()
                if result is None:
                    logger.warning(f"[{i+1}/{len(page_files)}] {Path(pf).name}: FAILED - extraction returned None")
                else:
                    results[i] = result
                    logger.info(f"[{i+1}/{len(page_files)}] {Path(pf).name}: OK ({len(result.text)} chars, {len(result.images)} images)")
            except Exception as e:
                logger.warning(f"[{i+1}/{len(page_files)}] {Path(pf).name}: ERROR - {e}")

    # Assign global image indices and fix path format
    global_index = 0
    for result in results:
        if result:
            for img in result.images:
                img.index = global_index
                # Fix path: update index to global with 4-digit padding, page stays the same
                img.path = f"{Path(img.path).parent}/p{img.page:04d}_{global_index:04d}.png"
                global_index += 1

    return results


def _extract_page(
    page_file: str,
    source_path: str,
    page_num: int,
    config: Config,
    adapter,
    image_handler,
) -> Optional[PageResult]:
    """Extract a single page with docling, save images.

    Returns None if extraction fails, allowing caller to distinguish
    between empty content and extraction errors.
    """
    try:
        result = adapter.process(
            file_path=page_file,
            config=config,
            image_handler=image_handler,
            source_path=source_path,
            page_num=page_num,
        )
        return result
    except Exception as e:
        logger.warning(f"[_extract_page] Exception: {e}")
        return None


def _process_single(
    file_path: str,
    config: Config,
    adapter,
    output_dir: str
) -> ExtractionResult:
    """Process a single-page or non-PDF document."""
    image_handler = ImageHandler(output_dir=output_dir)

    result = _extract_page(
        page_file=file_path,
        source_path=file_path,
        page_num=1,
        config=config,
        adapter=adapter,
        image_handler=image_handler
    )

    return ExtractionResult(
        source=file_path,
        doc_type=Path(file_path).suffix.lstrip("."),
        pages=[result] if result else [],
    )


def _merge_results(results: List[PageResult], source: str) -> ExtractionResult:
    """Merge page results into final extraction result."""
    valid_results = [r for r in results if r is not None]
    valid_results.sort(key=lambda x: x.page)

    return ExtractionResult(
        source=source,
        doc_type="pdf",
        pages=valid_results,
    )
