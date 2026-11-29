"""Load raw notes from pasted text, .txt, .md, and .pdf files."""

from dataclasses import dataclass
from pathlib import Path
from pypdf import PdfReader


@dataclass(frozen=True)
class SourceLine:
    """A single raw line from a note with its 1-based line number."""

    line_number: int
    text: str


@dataclass(frozen=True)
class LoadedDocument:
    """Raw loaded note preserving original line numbers and source metadata."""

    source: str
    file_type: str
    lines: tuple[SourceLine, ...]


SUPPORTED_EXTENSIONS: dict[str, str] = {
    ".txt": "txt",
    ".md": "md",
    ".markdown": "md",
    ".pdf": "pdf",
}


def load_text(text: str, source: str = "<pasted>", file_type: str = "text") -> LoadedDocument:
    """Load raw pasted text into a LoadedDocument with 1-based line numbers.

    Args:
        text: Raw input text.
        source: Human-readable source label.
        file_type: Format identifier ('text', 'txt', 'md', or 'pdf').

    Returns:
        LoadedDocument containing each original line and its 1-based line number.
    """
    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    raw_lines = normalized.split("\n") if normalized else []
    lines = tuple(
        SourceLine(line_number=idx, text=line)
        for idx, line in enumerate(raw_lines, start=1)
    )
    return LoadedDocument(source=source, file_type=file_type, lines=lines)


def _load_pdf(path: Path) -> LoadedDocument:
    """Extract text lines from a PDF file using pypdf."""
    reader = PdfReader(str(path))
    extracted_lines: list[SourceLine] = []
    line_num = 1
    for page in reader.pages:
        page_text = page.extract_text() or ""
        normalized = page_text.replace("\r\n", "\n").replace("\r", "\n")
        for raw_line in normalized.split("\n"):
            extracted_lines.append(SourceLine(line_number=line_num, text=raw_line))
            line_num += 1
    return LoadedDocument(
        source=str(path),
        file_type="pdf",
        lines=tuple(extracted_lines),
    )


def load_file(path: str | Path) -> LoadedDocument:
    """Load a .txt, .md, or .pdf file into a LoadedDocument.

    Args:
        path: Path to the input file.

    Returns:
        LoadedDocument with original 1-based line numbers.

    Raises:
        FileNotFoundError: If the file does not exist.
        ValueError: If the file extension is not supported.
    """
    file_path = Path(path)
    if not file_path.exists():
        raise FileNotFoundError(f"Note file not found: {file_path}")

    ext = file_path.suffix.lower()
    if ext not in SUPPORTED_EXTENSIONS:
        raise ValueError(
            f"Unsupported file type {ext!r}. Supported: {', '.join(sorted(SUPPORTED_EXTENSIONS))}"
        )

    file_type = SUPPORTED_EXTENSIONS[ext]
    if file_type == "pdf":
        return _load_pdf(file_path)

    content = file_path.read_text(encoding="utf-8")
    return load_text(content, source=str(file_path), file_type=file_type)
