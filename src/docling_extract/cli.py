# src/docling_extract/cli.py
"""CLI entry point for docling-wrapper."""
import json
import logging
import os
import sys

import click

from dotenv import load_dotenv
load_dotenv()

from docling_extract.config import Config
from docling_extract.pipeline import process_document

_log_level = os.getenv("LOG_LEVEL", "INFO").upper()
logging.basicConfig(
    level=_log_level,
    format="%(name)s - %(levelname)s - %(message)s"
)


@click.command()
@click.argument("file_path")
@click.option("-o", "--output", help="Output file path")
@click.option("-d", "--output-dir", default=".", help="Directory to save extracted images")
@click.option("--max-workers", default=None, type=int, help="Max parallel requests")
def cli(file_path, output, output_dir, max_workers):
    """docling-extract - document extraction via docling-serve."""
    if not os.path.exists(file_path):
        click.echo(f"Error: file not found: {file_path}")
        sys.exit(1)

    config = Config()
    click.echo(f"Processing document: {file_path}")

    try:
        result = process_document(
            file_path=file_path,
            config=config,
            output_dir=output_dir,
            max_workers=max_workers
        )

        output_data = result.to_dict()

        if output:
            with open(output, "w", encoding="utf-8") as f:
                json.dump(output_data, f, ensure_ascii=False, indent=2)
            click.echo(f"Output written to {output}")
        else:
            click.echo(json.dumps(output_data, ensure_ascii=False, indent=2))

    except Exception as e:
        click.echo(f"Error: {e}")
        raise


if __name__ == "__main__":
    cli()
