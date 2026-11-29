"""Tests for Phase 3 extractive TextRank summarizer."""

from pathlib import Path

from config import SummarizerConfig
from notes_summarizer.ingestion.cleaner import clean_document
from notes_summarizer.ingestion.loaders import load_file
from notes_summarizer.preprocessing.segmenter import segment_lines
from notes_summarizer.summarizers.textrank import TextRankSummarizer


def _load_sample_segments(filename: str):
    sample_path = Path(__file__).resolve().parent.parent / "samples" / filename
    doc = load_file(sample_path)
    return segment_lines(clean_document(doc))


def test_textrank_respects_length_and_original_order() -> None:
    """TextRank returns N items in their original document order with line numbers."""
    segments = _load_sample_segments("meeting_notes.md")
    summarizer = TextRankSummarizer(SummarizerConfig(summary_length="short"))

    result = summarizer.summarize(segments)
    assert result.method == "textrank"
    assert len(result.items) == 3

    indices = [item.segment_index for item in result.items]
    assert indices == sorted(indices)
    assert all(item.line_number is not None and len(item.source_lines) >= 1 for item in result.items)


def test_textrank_override_num_sentences_on_study_notes() -> None:
    """Passing num_sentences overrides the config default."""
    segments = _load_sample_segments("study_notes.txt")
    summarizer = TextRankSummarizer(SummarizerConfig(summary_length="short"))

    result = summarizer.summarize(segments, num_sentences=4)
    assert len(result.items) == 4


def test_textrank_handles_empty_and_short_inputs() -> None:
    """Empty segments return empty result; short notes return all non-heading segments."""
    summarizer = TextRankSummarizer()
    assert summarizer.summarize([]).items == ()

    segments = _load_sample_segments("personal_notes.md")[:3]
    result = summarizer.summarize(segments, num_sentences=5)
    assert len(result.items) <= 3
    assert len(result.items) >= 1
