"""Tests for Phase 2 preprocessing: segmenter, tokenizer, and chunker."""

from notes_summarizer.ingestion.cleaner import clean_document
from notes_summarizer.ingestion.loaders import load_text
from notes_summarizer.preprocessing.chunker import chunk_segments
from notes_summarizer.preprocessing.segmenter import segment_lines, split_sentences_with_offsets
from notes_summarizer.preprocessing.tokenizer import lemmatize_token, normalize_tokens


def test_segmenter_keeps_bullets_and_abbreviations() -> None:
    """Bullets stay single units and abbreviations like 'e.g.' do not split sentences."""
    raw = (
        "# Notes\n"
        "Terms act as a logical clock (e.g. a partitioned node). Dr. Smith agreed.\n"
        "- Follow up with TA about lab 3.\n"
    )
    cleaned = clean_document(load_text(raw, file_type="md"))
    segments = segment_lines(cleaned)

    assert len(segments) == 4
    assert segments[0].is_heading is True
    assert segments[1].text == "Terms act as a logical clock (e.g. a partitioned node)."
    assert segments[1].line_number == 2
    assert segments[2].text == "Dr. Smith agreed."
    assert segments[2].line_number == 2
    assert segments[2].start_offset > segments[1].start_offset
    assert segments[3].is_bullet is True
    assert segments[3].line_number == 3


def test_split_sentences_offsets_match_original() -> None:
    """Character offsets slice back to the exact sentence text."""
    text = "First sentence here. Second sentence follows!"
    spans = split_sentences_with_offsets(text)
    assert len(spans) == 2
    for sent, start, end in spans:
        assert text[start:end] == sent


def test_tokenizer_removes_stopwords_and_lemmatizes() -> None:
    """Tokenizer drops stopwords and normalizes plurals and verb endings."""
    tokens = normalize_tokens("The servers were running quickly and writing logs.")
    assert "the" not in tokens
    assert "were" not in tokens
    assert "server" in tokens
    assert "run" in tokens
    assert "write" in tokens
    assert lemmatize_token("policies") == "policy"


def test_chunker_splits_long_documents_with_overlap() -> None:
    """Long documents split into multiple chunks with configured overlap."""
    lines = [f"- Bullet item number {i} with enough text to fill space." for i in range(1, 21)]
    cleaned = clean_document(load_text("\n".join(lines), file_type="md"))
    segments = segment_lines(cleaned)

    chunks = chunk_segments(segments, max_chars=250, overlap_segments=1)
    assert len(chunks) > 1
    assert chunks[0].segments[-1] == chunks[1].segments[0]
    assert all(len(c.source_lines) > 0 for c in chunks)
