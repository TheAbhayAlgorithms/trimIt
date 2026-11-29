"""Extractive TextRank summarizer using TF-IDF, cosine similarity, and PageRank."""

import networkx as nx
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from config import SummarizerConfig, resolve_sentence_count
from notes_summarizer.preprocessing.segmenter import Segment
from notes_summarizer.preprocessing.tokenizer import normalize_tokens
from notes_summarizer.summarizers.base import Summarizer, SummaryItem, SummaryResult


class TextRankSummarizer(Summarizer):
    """Extractive summarizer that ranks note segments via TextRank."""

    def __init__(self, config: SummarizerConfig | None = None) -> None:
        """Initialize the summarizer with optional configuration."""
        self.config = config or SummarizerConfig()

    def _prepare_corpus(self, candidates: list[Segment]) -> list[str]:
        """Normalize segment text for TF-IDF vectorization."""
        corpus: list[str] = []
        for seg in candidates:
            tokens = normalize_tokens(seg.text, language=self.config.language)
            corpus.append(" ".join(tokens) if tokens else seg.text.lower())
        return corpus

    def _score_segments(self, candidates: list[Segment]) -> list[float]:
        """Compute PageRank scores for candidate segments."""
        corpus = self._prepare_corpus(candidates)
        try:
            vectorizer = TfidfVectorizer()
            tfidf_matrix = vectorizer.fit_transform(corpus)
        except ValueError:
            return [1.0 / len(candidates)] * len(candidates)

        sim_matrix = cosine_similarity(tfidf_matrix)
        np.fill_diagonal(sim_matrix, 0.0)

        if float(sim_matrix.sum()) == 0.0:
            return [1.0 / len(candidates)] * len(candidates)

        graph = nx.from_numpy_array(sim_matrix)
        try:
            scores_map = nx.pagerank(graph, max_iter=200)
            return [float(scores_map.get(i, 0.0)) for i in range(len(candidates))]
        except nx.PowerIterationFailedConvergence:
            return [float(sim_matrix[i].sum()) for i in range(len(candidates))]

    def summarize(
        self,
        segments: list[Segment],
        num_sentences: int | str | None = None,
    ) -> SummaryResult:
        """Select the top N segments by TextRank and return them in original order.

        Args:
            segments: Preprocessed note segments.
            num_sentences: Optional length preset or integer count.

        Returns:
            SummaryResult with top-ranked segments in original document order.
        """
        if not segments:
            return SummaryResult(items=(), method="textrank")

        target_n = resolve_sentence_count(
            num_sentences if num_sentences is not None else self.config.summary_length
        )

        candidates = [seg for seg in segments if not seg.is_heading]
        if not candidates:
            candidates = list(segments)

        if len(candidates) <= target_n:
            items = tuple(
                SummaryItem(
                    text=seg.text,
                    score=1.0,
                    segment_index=seg.index,
                    line_number=seg.line_number,
                    source_lines=seg.source_lines,
                )
                for seg in candidates
            )
            return SummaryResult(items=items, method="textrank")

        scores = self._score_segments(candidates)
        ranked_indices = sorted(
            range(len(candidates)),
            key=lambda idx: (-scores[idx], candidates[idx].index),
        )[:target_n]
        ordered_indices = sorted(ranked_indices, key=lambda idx: candidates[idx].index)

        items = tuple(
            SummaryItem(
                text=candidates[idx].text,
                score=round(scores[idx], 6),
                segment_index=candidates[idx].index,
                line_number=candidates[idx].line_number,
                source_lines=candidates[idx].source_lines,
            )
            for idx in ordered_indices
        )
        return SummaryResult(items=items, method="textrank")
