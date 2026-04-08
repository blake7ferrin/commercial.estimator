from pathlib import Path

from pypdf import PdfReader


def pdf_page_count(file_path: str | Path) -> int:
    reader = PdfReader(file_path)
    return len(reader.pages)
