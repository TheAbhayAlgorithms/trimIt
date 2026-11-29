"""Split long segmented notes into manageable chunks with small overlap."""

from dataclasses import dataclass
import re

from notes_summarizer.preprocessing.segmenter import Segment

_DATE_HEADER_RE = re.compile(
    r"^(?:date\s*:|\d{4}-\d{2}-\d{2}\b|(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\s+\d{1,2}\b)",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class Chunk:
    """A contiguous group of segments with optional heading context."""

    index: int
    heading: str | None
    segments: tuple[Segment, ...]
    text: str
    source_lines: tuple[int, ...]


def _is_section_boundary(seg: Segment) -> bool:
    """Return True if segment marks a heading or date boundary."""
    return seg.is_heading or bool(_DATE_HEADER_RE.match(seg.text.strip()))


def _build_chunk(index: int, heading: str | None, segs: list[Segment]) -> Chunk:
    """Construct a Chunk from a non-empty list of segments."""
    lines_seen: list[int] = []
    for seg in segs:
        for ln in seg.source_lines:
            if ln not in lines_seen:
                lines_seen.append(ln)
    return Chunk(
        index=index,
        heading=heading,
        segments=tuple(segs),
        text="\n".join(s.text for s in segs),
        source_lines=tuple(lines_seen),
    )


def chunk_segments(
    segments: list[Segment],
    max_chars: int = 2500,
    overlap_segments: int = 1,
) -> list[Chunk]:
    """Group segments into chunks respecting headings, dates, and max_chars.

    Args:
        segments: Ordered list of Segment objects.
        max_chars: Soft character limit per chunk.
        overlap_segments: Number of trailing segments carried into the next chunk
            when splitting a long section mid-stream.

    Returns:
        List of Chunk objects covering all input segments.
    """
    if not segments:
        return []
    if max_chars < 1:
        raise ValueError("max_chars must be at least 1.")
    if overlap_segments < 0:
        raise ValueError("overlap_segments must be non-negative.")

    chunks: list[Chunk] = []
    current: list[Segment] = []
    current_chars = 0
    current_heading: str | None = None

    for seg in segments:
        seg_len = len(seg.text)
        is_boundary = _is_section_boundary(seg)

        if current and is_boundary and current_chars + seg_len > max_chars // 2:
            chunks.append(_build_chunk(len(chunks), current_heading, current))
            current = []
            current_chars = 0
        elif current and current_chars + seg_len > max_chars:
            chunks.append(_build_chunk(len(chunks), current_heading, current))
            overlap = current[-overlap_segments:] if overlap_segments > 0 else []
            current = list(overlap)
            current_chars = sum(len(s.text) for s in current)

        if seg.is_heading:
            current_heading = seg.text
        current.append(seg)
        current_chars += seg_len

    if current:
        chunks.append(_build_chunk(len(chunks), current_heading, current))

    return chunks
