"""Tests for Phase 6 verification: grounding and unsupported claim checker."""

from notes_summarizer.ingestion.cleaner import clean_document
from notes_summarizer.ingestion.loaders import load_text
from notes_summarizer.preprocessing.segmenter import segment_lines
from notes_summarizer.summarizers.base import SummaryItem
from notes_summarizer.verification.checker import check_unsupported_claims
from notes_summarizer.verification.grounding import find_ungrounded_items, ground_summary_items


def _segments_from_text(text: str):
    return segment_lines(clean_document(load_text(text)))


def test_grounding_infers_missing_source_lines() -> None:
    """Items missing source_lines are matched back to the best source segment."""
    segments = _segments_from_text(
        "Backend API latency dropped by 35%.\n"
        "Priya will fix the PDF export bug by Friday.\n"
    )
    ungrounded = [
        SummaryItem(
            text="Priya will fix the PDF export bug.",
            score=1.0,
            segment_index=None,
            line_number=None,
            source_lines=(),
        )
    ]

    grounded = ground_summary_items(ungrounded, segments)
    assert grounded[0].source_lines == (2,)
    assert grounded[0].line_number == 2
    assert find_ungrounded_items(grounded, [], []) == []


def test_checker_flags_deliberately_wrong_summary() -> None:
    """Deliberately fabricated names, numbers, and claims are flagged."""
    segments = _segments_from_text(
        "Backend API latency dropped by 35% after connection pooling.\n"
        "Priya will fix the PDF export bug by Friday.\n"
    )
    wrong_items = [
        SummaryItem(
            text="Alice reduced latency by 90% and launched on Mars.",
            score=1.0,
            segment_index=None,
            line_number=1,
            source_lines=(1,),
        )
    ]

    warnings = check_unsupported_claims(wrong_items, segments)
    assert len(warnings) == 1
    assert "90%" in warnings[0].unsupported_tokens
    assert "Alice" in warnings[0].unsupported_tokens
    assert "Mars" in warnings[0].unsupported_tokens


def test_checker_accepts_faithful_summary() -> None:
    """Faithful summary items produce zero claim warnings."""
    segments = _segments_from_text(
        "Backend API latency dropped by 35% after connection pooling.\n"
        "Priya will fix the PDF export bug by Friday.\n"
    )
    faithful_items = [
        SummaryItem(
            text="Backend API latency dropped by 35%.",
            score=1.0,
            segment_index=0,
            line_number=1,
            source_lines=(1,),
        )
    ]

    assert check_unsupported_claims(faithful_items, segments) == []
