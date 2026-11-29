"""Rule-based extractor for decisions recorded in notes."""

from dataclasses import dataclass
import re

from notes_summarizer.preprocessing.segmenter import Segment

_DECISION_RE = re.compile(
    r"\b(?:decided|agreed|going with|approved|confirmed|settled on|chose to)\b",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class DecisionItem:
    """A decision statement linked to its source line numbers."""

    decision: str
    line_number: int
    source_lines: tuple[int, ...]


def extract_decisions(segments: list[Segment]) -> list[DecisionItem]:
    """Extract decision statements from segmented notes.

    Args:
        segments: Preprocessed note segments.

    Returns:
        List of DecisionItem objects in document order.
    """
    decisions: list[DecisionItem] = []
    for seg in segments:
        if seg.is_heading:
            continue
        if _DECISION_RE.search(seg.text):
            decisions.append(
                DecisionItem(
                    decision=seg.text.strip(),
                    line_number=seg.line_number,
                    source_lines=seg.source_lines,
                )
            )
    return decisions
