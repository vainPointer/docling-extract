from setuptools import setup, find_packages

setup(
    name="docling-extract",
    version="0.3.0",
    description="Document extraction tool via docling-serve",
    author="cnstrong",
    package_dir={"": "src"},
    packages=find_packages(where="src"),
    install_requires=[
        "click>=8.0",
        "requests>=2.31.0",
        "pymupdf>=1.27.2.3",
        "python-dotenv>=1.0.0",
        "docling>=2.0.0",
        "docling-serve>=1.0.0",
    ],
    entry_points={
        "console_scripts": [
            "docling-extract=docling_extract.cli:cli",
        ],
    },
    python_requires=">=3.11",
)
