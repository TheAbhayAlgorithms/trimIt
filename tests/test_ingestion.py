"""Tests for Phase 1 ingestion: loaders and cleaner."""

from pathlib import Path
from pypdf import PdfWriter
import pytest

from notes_summarizer.ingestion.cleaner import clean_document
from notes_summarizer.ingestion.loaders import load_file, load_text


def test_load_text_preserves_line_numbers() -> None:
    """Pasted text keeps 1-based line numbers including blank lines."""
    doc = load_text("First line\n\nThird line\r\nFourth line")
    assert doc.file_type == "text"
    assert [(l.line_number, l.text) for l in doc.lines] == [
        (1, "First line"),
        (2, ""),
        (3, "Third line"),
        (4, "Fourth line"),
    ]


def test_clean_messy_markdown_preserves_line_numbers() -> None:
    """Cleaning strips headings, emphasis, and blank lines while keeping line numbers."""
    raw = (
        "#   Weekly Sync  \n"
        "\n"
        "   \n"
        "- **Priya** will fix [PDF bug](https://example.com) by Friday.\n"
        "- [ ] Review `config.py` tomorrow.\n"
    )
    doc = load_text(raw, file_type="md")
    cleaned = clean_document(doc)

    assert len(cleaned) == 3
    assert cleaned[0].line_number == 1
    assert cleaned[0].is_heading is True
    assert cleaned[0].text == "Weekly Sync"

    assert cleaned[1].line_number == 4
    assert cleaned[1].is_bullet is True
    assert cleaned[1].text == "Priya will fix PDF bug by Friday."

    assert cleaned[2].line_number == 5
    assert cleaned[2].is_bullet is True
    assert cleaned[2].text == "[ ] Review config.py tomorrow."


def test_clean_broken_pdf_line_wraps() -> None:
    """Broken mid-sentence PDF wraps merge and retain all source line numbers."""
    raw = (
        "Distributed systems replicate state\n"
        "across multiple nodes for reliability.\n"
        "Next line starts a new sentence."
    )
    doc = load_text(raw, source="sample.pdf", file_type="pdf")
    cleaned = clean_document(doc, fix_line_wraps=True)

    assert len(cleaned) == 2
    assert cleaned[0].line_number == 1
    assert cleaned[0].source_lines == (1, 2)
    assert cleaned[0].text == "Distributed systems replicate state across multiple nodes for reliability."
    assert cleaned[1].line_number == 3
    assert cleaned[1].source_lines == (3,)


def test_load_file_missing_and_unsupported(tmp_path: Path) -> None:
    """Missing files and unsupported extensions raise clear errors."""
    with pytest.raises(FileNotFoundError):
        load_file(tmp_path / "does_not_exist.txt")

    bad_file = tmp_path / "notes.docx"
    bad_file.write_text("hello", encoding="utf-8")
    with pytest.raises(ValueError, match="Unsupported file type"):
        load_file(bad_file)


def test_load_pdf_file(tmp_path: Path) -> None:
    """load_file reads a valid PDF file without crashing."""
    pdf_path = tmp_path / "sample.pdf"
    writer = PdfWriter()
    writer.add_blank_page(width=200, height=200)
    with pdf_path.open("wb") as f:
        writer.write(f)

    doc = load_file(pdf_path)
    assert doc.file_type == "pdf"
    assert doc.source == str(pdf_path)
    assert len(doc.lines) >= 1
