# TODO

## Pending

- [ ] Brainstorm image description generation
- [ ] Generate image descriptions for extracted images
- [ ] Recursively process EML attachments (e.g., PDF inside EML should be extracted via docling-serve)
- [ ] Implement Windows-only DOC/XLS/PPT→DOCX/XLSX/PPTX conversion using pywin32 (LibreOffice works on Linux/macOS/Windows)

## Completed

- [x] Update pipeline.py for .eml support
- [x] Create EMLAdapter
- [x] Add EML adapter tests
- [x] Create PPTAdapter using LibreOffice for .ppt → .pptx conversion (works on Linux/macOS/Windows with LibreOffice installed)
- [x] Create XLSAdapter using LibreOffice for .xls → .xlsx conversion (works on Linux/macOS/Windows with LibreOffice installed)
- [x] Create DOCAdapter using LibreOffice for .doc → .docx conversion (works on Linux/macOS/Windows with LibreOffice installed)
