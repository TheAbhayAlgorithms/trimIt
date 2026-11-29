"""Map summary items back to source line numbers and verify traceability."""

from collections.abc import Sequence

from notes_summarizer.extractors.action_items import ActionItem
from notes_summarizer.preprocessing.segmenter import Segment
from notes_summarizer.preprocessing.tokenizer import normalize_tokens
from notes_summarizer.summarizers.base import SummaryItem


def _best_matching_lines(text: str, segments: list[Segment]) -> tuple[int, ...]:
    """Find the source lines of the segment with highest token overlap."""
    query_tokens = set(normalize_tokens(text))
    if not query_tokens or not segments:
        return ()

    best_score = 0.0
    best_lines: tuple[int, ...] = ()
    for seg in segments:
        if seg.is_heading:
            continue
        seg_tokens = set(normalize_tokens(seg.text))
        if not seg_tokens:
            continue
        union_len = len(query_tokens | seg_tokens)
        score = len(query_tokens & seg_tokens) / union_len if union_len else 0.0
        if score > best_score:
            best_score = score
            best_lines = seg.source_lines

    return best_lines if best_score > 0.0 else ()


def ground_summary_items(
    items: Sequence[SummaryItem],
    segments: list[Segment],
) -> list[SummaryItem]:
    """Ensure every SummaryItem carries valid source line numbers from the notes.

    Args:
        items: Summary items produced by extractive or abstractive summarizers.
        segments: Source segments from the note.

    Returns:
        List of SummaryItem objects with verified or inferred source_lines.
    """
    valid_lines = {ln for seg in segments for ln in seg.source_lines}
    grounded: list[SummaryItem] = []

    for item in items:
        kept_lines = tuple(ln for ln in item.source_lines if ln in valid_lines)
        if not kept_lines:
            kept_lines = _best_matching_lines(item.text, segments)

        grounded.append(
            SummaryItem(
                text=item.text,
                score=item.score,
                segment_index=item.segment_index,
                line_number=kept_lines[0] if kept_lines else item.line_number,
                source_lines=kept_lines,
            )
        )

    return grounded


def find_ungrounded_items(
    summary_items: Sequence[SummaryItem],
    key_points: Sequence[SummaryItem],
    action_items: Sequence[ActionItem],
) -> list[str]:
    """Return descriptions of any output items missing source line numbers."""
    missing: list[str] = []
    for item in summary_items:
        if not item.source_lines:
            missing.append(f"summary: {item.text}")
    for kp in key_points:
        if not kp.source_lines:
            missing.append(f"key_point: {kp.text}")
    for action in action_items:
        if not action.source_lines:
            missing.append(f"action: {action.task}")
    return missing
