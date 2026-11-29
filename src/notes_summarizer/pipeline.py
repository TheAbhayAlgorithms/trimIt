"""End-to-end pipeline wiring ingestion, preprocessing, summarization, extraction, and verification."""

from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from config import SummarizerConfig, resolve_sentence_count
from notes_summarizer.extractors.action_items import ActionItem, extract_action_items
from notes_summarizer.extractors.decisions import DecisionItem, extract_decisions
from notes_summarizer.extractors.keywords import KeywordItem, extract_keywords
from notes_summarizer.ingestion.cleaner import clean_document
from notes_summarizer.ingestion.loaders import LoadedDocument, load_file, load_text
from notes_summarizer.llm.fallback import FallbackSummarizer
from notes_summarizer.preprocessing.chunker import chunk_segments
from notes_summarizer.preprocessing.segmenter import Segment, segment_lines
from notes_summarizer.summarizers.base import SummaryItem
from notes_summarizer.summarizers.textrank import TextRankSummarizer
from notes_summarizer.verification.checker import ClaimWarning, check_unsupported_claims
from notes_summarizer.verification.grounding import ground_summary_items

VALID_MODES: frozenset[str] = frozenset({"all", "summary", "keypoints", "actions"})


@dataclass(frozen=True)
class SummarizationReport:
    """Complete, traceable output from the Notes Summarizer pipeline."""

    source: str
    method: str
    is_fallback: bool
    summary: tuple[SummaryItem, ...]
    key_points: tuple[SummaryItem, ...]
    action_items: tuple[ActionItem, ...]
    decisions: tuple[DecisionItem, ...]
    keywords: tuple[KeywordItem, ...]
    warnings: tuple[ClaimWarning, ...]

    def to_dict(self) -> dict[str, Any]:
        """Convert the report into a JSON-serializable dictionary."""
        return asdict(self)


def _summarize_with_chunks(
    segments: list[Segment],
    config: SummarizerConfig,
    target_n: int,
) -> tuple[list[SummaryItem], str, bool]:
    """Summarize segments directly or across chunks for very long notes."""
    summarizer = FallbackSummarizer(config=config)
    chunks = chunk_segments(
        segments,
        max_chars=config.chunk_max_chars,
        overlap_segments=config.chunk_overlap_segments,
    )
    if len(chunks) <= 1:
        result = summarizer.summarize(segments, num_sentences=target_n)
        return list(result.items), result.method, result.is_fallback

    per_chunk_n = max(1, (target_n + len(chunks) - 1) // len(chunks))
    collected: list[SummaryItem] = []
    seen_texts: set[str] = set()
    method = "textrank"
    is_fallback = False

    for chunk in chunks:
        res = summarizer.summarize(list(chunk.segments), num_sentences=per_chunk_n)
        method = res.method
        is_fallback = is_fallback or res.is_fallback
        for item in res.items:
            if item.text not in seen_texts:
                seen_texts.add(item.text)
                collected.append(item)

    return collected[:target_n], method, is_fallback


def summarize_document(
    doc: LoadedDocument,
    config: SummarizerConfig | None = None,
    length: str | int | None = None,
    mode: str = "all",
) -> SummarizationReport:
    """Run the full Notes Summarizer pipeline on a LoadedDocument.

    Args:
        doc: Raw LoadedDocument from ingestion.loaders.
        config: Optional SummarizerConfig instance.
        length: Optional summary length override ('short', 'medium', 'long', or int).
        mode: Output mode ('all', 'summary', 'keypoints', or 'actions').

    Returns:
        SummarizationReport with grounded summary, key points, actions, decisions,
        keywords, and any verification warnings.
    """
    normalized_mode = mode.strip().lower()
    if normalized_mode not in VALID_MODES:
        raise ValueError(
            f"Invalid mode {mode!r}. Expected one of: {', '.join(sorted(VALID_MODES))}."
        )

    cfg = config or SummarizerConfig()
    target_n = resolve_sentence_count(length if length is not None else cfg.summary_length)

    cleaned = clean_document(doc)
    segments = segment_lines(cleaned)

    if not segments:
        return SummarizationReport(
            source=doc.source,
            method="textrank",
            is_fallback=False,
            summary=(),
            key_points=(),
            action_items=(),
            decisions=(),
            keywords=(),
            warnings=(),
        )

    summary_items: list[SummaryItem] = []
    key_points: list[SummaryItem] = []
    method = "textrank"
    is_fallback = False

    if normalized_mode in ("all", "summary"):
        raw_summary, method, is_fallback = _summarize_with_chunks(segments, cfg, target_n)
        summary_items = ground_summary_items(raw_summary, segments)

    if normalized_mode in ("all", "keypoints"):
        kp_count = max(target_n, 5) if normalized_mode == "keypoints" else min(max(target_n + 2, 5), len(segments))
        kp_result = TextRankSummarizer(cfg).summarize(segments, num_sentences=kp_count)
        key_points = ground_summary_items(kp_result.items, segments)

    actions = (
        tuple(extract_action_items(segments))
        if normalized_mode in ("all", "actions")
        else ()
    )
    decisions = (
        tuple(extract_decisions(segments))
        if normalized_mode == "all"
        else ()
    )
    keywords = (
        tuple(extract_keywords(segments, max_keywords=cfg.max_keywords, language=cfg.language))
        if normalized_mode == "all"
        else ()
    )

    warnings = (
        tuple(check_unsupported_claims(summary_items, segments))
        if summary_items
        else ()
    )

    return SummarizationReport(
        source=doc.source,
        method=method,
        is_fallback=is_fallback,
        summary=tuple(summary_items),
        key_points=tuple(key_points),
        action_items=actions,
        decisions=decisions,
        keywords=keywords,
        warnings=warnings,
    )


def summarize_text(
    text: str,
    config: SummarizerConfig | None = None,
    length: str | int | None = None,
    mode: str = "all",
    source: str = "<pasted>",
) -> SummarizationReport:
    """Convenience wrapper to summarize raw pasted text."""
    doc = load_text(text, source=source, file_type="text")
    return summarize_document(doc, config=config, length=length, mode=mode)


def summarize_file(
    path: str | Path,
    config: SummarizerConfig | None = None,
    length: str | int | None = None,
    mode: str = "all",
) -> SummarizationReport:
    """Convenience wrapper to load and summarize a .txt, .md, or .pdf file."""
    doc = load_file(path)
    return summarize_document(doc, config=config, length=length, mode=mode)
