"""Clean raw loaded lines while preserving original source line numbers."""

from dataclasses import dataclass
import re

from notes_summarizer.ingestion.loaders import LoadedDocument, SourceLine

_HEADING_RE = re.compile(r"^\s{0,3}(#{1,6})\s+(.+?)\s*#*\s*$")
_CHECKBOX_RE = re.compile(r"^\s*[-*•]\s+(\[[ xX]\])\s+(.*)$")
_BULLET_RE = re.compile(r"^\s*(?:[-*•]+|\d+[.)])\s+(.*)$")
_MULTI_SPACE_RE = re.compile(r"[ \t]+")
_MD_LINK_RE = re.compile(r"\[([^\]]+)\]\([^)]+\)")
_MD_EMPHASIS_RE = re.compile(r"(\*\*|__|\*|_|`)")
_TERMINAL_PUNCT_RE = re.compile(r"[.!?:;]$")


@dataclass(frozen=True)
class CleanedLine:
    """A cleaned line of text linked back to one or more original line numbers."""

    line_number: int
    source_lines: tuple[int, ...]
    text: str
    is_heading: bool = False
    is_bullet: bool = False


def _strip_markdown_noise(text: str) -> str:
    """Remove inline markdown formatting while preserving readable text."""
    text = _MD_LINK_RE.sub(r"\1", text)
    text = _MD_EMPHASIS_RE.sub("", text)
    return _MULTI_SPACE_RE.sub(" ", text).strip()


def _parse_line(raw: SourceLine) -> CleanedLine | None:
    """Normalize a single SourceLine, returning None if it is blank."""
    stripped = _MULTI_SPACE_RE.sub(" ", raw.text).strip()
    if not stripped:
        return None

    heading_match = _HEADING_RE.match(stripped)
    if heading_match:
        cleaned_text = _strip_markdown_noise(heading_match.group(2))
        if not cleaned_text:
            return None
        return CleanedLine(
            line_number=raw.line_number,
            source_lines=(raw.line_number,),
            text=cleaned_text,
            is_heading=True,
            is_bullet=False,
        )

    checkbox_match = _CHECKBOX_RE.match(stripped)
    if checkbox_match:
        box = checkbox_match.group(1)
        body = _strip_markdown_noise(checkbox_match.group(2))
        return CleanedLine(
            line_number=raw.line_number,
            source_lines=(raw.line_number,),
            text=f"{box} {body}".strip(),
            is_heading=False,
            is_bullet=True,
        )

    bullet_match = _BULLET_RE.match(stripped)
    if bullet_match:
        body = _strip_markdown_noise(bullet_match.group(1))
        if not body:
            return None
        return CleanedLine(
            line_number=raw.line_number,
            source_lines=(raw.line_number,),
            text=body,
            is_heading=False,
            is_bullet=True,
        )

    cleaned_text = _strip_markdown_noise(stripped)
    if not cleaned_text:
        return None
    return CleanedLine(
        line_number=raw.line_number,
        source_lines=(raw.line_number,),
        text=cleaned_text,
        is_heading=False,
        is_bullet=False,
    )


def _should_merge_wrap(current: CleanedLine, nxt: CleanedLine) -> bool:
    """Return True when two consecutive lines look like a broken line wrap."""
    if current.is_heading or nxt.is_heading or nxt.is_bullet:
        return False
    if nxt.line_number - current.source_lines[-1] > 1:
        return False
    if _TERMINAL_PUNCT_RE.search(current.text):
        return False
    return bool(nxt.text) and nxt.text[0].islower()


def clean_document(
    doc: LoadedDocument,
    fix_line_wraps: bool | None = None,
) -> list[CleanedLine]:
    """Clean a LoadedDocument into normalized CleanedLine objects.

    Args:
        doc: Raw LoadedDocument from loaders.py.
        fix_line_wraps: Whether to join broken mid-sentence line wraps.
            Defaults to True for PDFs and False for other formats.

    Returns:
        List of CleanedLine items with original source line numbers preserved.
    """
    if fix_line_wraps is None:
        fix_line_wraps = doc.file_type == "pdf"

    parsed: list[CleanedLine] = []
    for raw in doc.lines:
        item = _parse_line(raw)
        if item is not None:
            parsed.append(item)

    if not fix_line_wraps or len(parsed) < 2:
        return parsed

    merged: list[CleanedLine] = []
    for item in parsed:
        if merged and _should_merge_wrap(merged[-1], item):
            prev = merged[-1]
            merged[-1] = CleanedLine(
                line_number=prev.line_number,
                source_lines=prev.source_lines + item.source_lines,
                text=f"{prev.text} {item.text}",
                is_heading=prev.is_heading,
                is_bullet=prev.is_bullet,
            )
        else:
            merged.append(item)
    return merged
