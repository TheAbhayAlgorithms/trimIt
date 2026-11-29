"""Split cleaned note lines into sentence and bullet segments with source offsets."""

from dataclasses import dataclass
import re

from notes_summarizer.ingestion.cleaner import CleanedLine

_ABBREVIATIONS: frozenset[str] = frozenset(
    {
        "e.g.",
        "i.e.",
        "dr.",
        "mr.",
        "mrs.",
        "ms.",
        "prof.",
        "vs.",
        "etc.",
        "fig.",
        "no.",
        "inc.",
        "ltd.",
        "st.",
        "jan.",
        "feb.",
        "mar.",
        "apr.",
        "aug.",
        "sep.",
        "oct.",
        "nov.",
        "dec.",
    }
)

_SENTENCE_BOUNDARY_RE = re.compile(r"([.!?]+)\s+(?=[A-Z0-9\"'(\[])")


@dataclass(frozen=True)
class Segment:
    """A single sentence or bullet unit traceable to its source line and character offsets."""

    index: int
    text: str
    line_number: int
    source_lines: tuple[int, ...]
    start_offset: int
    end_offset: int
    is_heading: bool = False
    is_bullet: bool = False


def _ends_with_abbreviation(prefix: str) -> bool:
    """Return True if the text before a period ends with a known abbreviation."""
    tokens = prefix.strip().split()
    if not tokens:
        return False
    last = tokens[-1].lower().strip("\"'(")
    return last in _ABBREVIATIONS


def split_sentences_with_offsets(text: str) -> list[tuple[str, int, int]]:
    """Split prose text into sentences with (sentence_text, start_offset, end_offset).

    Respects common abbreviations like 'e.g.', 'i.e.', and 'Dr.'.
    """
    if not text.strip():
        return []

    spans: list[tuple[str, int, int]] = []
    start = 0
    for match in _SENTENCE_BOUNDARY_RE.finditer(text):
        punct_end = match.end(1)
        candidate_prefix = text[start:punct_end]
        if _ends_with_abbreviation(candidate_prefix):
            continue
        piece = candidate_prefix.strip()
        if piece:
            leading_ws = len(candidate_prefix) - len(candidate_prefix.lstrip())
            spans.append((piece, start + leading_ws, punct_end))
        start = match.end()

    tail = text[start:]
    if tail.strip():
        leading_ws = len(tail) - len(tail.lstrip())
        trailing_ws = len(tail) - len(tail.rstrip())
        spans.append((tail.strip(), start + leading_ws, len(text) - trailing_ws))
    return spans


def segment_lines(lines: list[CleanedLine]) -> list[Segment]:
    """Convert CleanedLine items into Segment units, keeping bullets intact.

    Args:
        lines: Cleaned lines from ingestion.cleaner.

    Returns:
        Ordered list of Segment objects with line numbers and character offsets.
    """
    segments: list[Segment] = []
    idx = 0
    for line in lines:
        if line.is_heading or line.is_bullet:
            segments.append(
                Segment(
                    index=idx,
                    text=line.text,
                    line_number=line.line_number,
                    source_lines=line.source_lines,
                    start_offset=0,
                    end_offset=len(line.text),
                    is_heading=line.is_heading,
                    is_bullet=line.is_bullet,
                )
            )
            idx += 1
            continue

        for sent_text, start_off, end_off in split_sentences_with_offsets(line.text):
            segments.append(
                Segment(
                    index=idx,
                    text=sent_text,
                    line_number=line.line_number,
                    source_lines=line.source_lines,
                    start_offset=start_off,
                    end_offset=end_off,
                    is_heading=False,
                    is_bullet=False,
                )
            )
            idx += 1

    return segments
