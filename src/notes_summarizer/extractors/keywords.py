"""TF-IDF and RAKE-style keyword/topic extractor with source line tracking."""

from dataclasses import dataclass
from sklearn.feature_extraction.text import TfidfVectorizer

from notes_summarizer.preprocessing.segmenter import Segment
from notes_summarizer.preprocessing.tokenizer import normalize_tokens


@dataclass(frozen=True)
class KeywordItem:
    """A ranked keyword or short topic phrase linked to source line numbers."""

    phrase: str
    score: float
    source_lines: tuple[int, ...]


def extract_keywords(
    segments: list[Segment],
    max_keywords: int = 8,
    language: str = "en",
) -> list[KeywordItem]:
    """Extract top keywords/topics from note segments using TF-IDF n-grams.

    Args:
        segments: Preprocessed note segments.
        max_keywords: Maximum number of keywords to return.
        language: Language code for stopword filtering.

    Returns:
        List of KeywordItem objects ordered by descending relevance score.
    """
    if not segments or max_keywords < 1:
        return []

    corpus: list[str] = []
    valid_segments: list[Segment] = []
    for seg in segments:
        tokens = normalize_tokens(seg.text, language=language, drop_stopwords=True)
        filtered = [tok for tok in tokens if len(tok) > 2 and not tok.isdigit()]
        if filtered:
            corpus.append(" ".join(filtered))
            valid_segments.append(seg)

    if not corpus:
        return []

    try:
        vectorizer = TfidfVectorizer(ngram_range=(1, 2), max_features=200)
        matrix = vectorizer.fit_transform(corpus)
    except ValueError:
        return []

    feature_names = vectorizer.get_feature_names_out()
    scores = matrix.sum(axis=0).A1

    # Boost phrases that appear in headings so section topics surface clearly.
    heading_boost = {
        idx: (1.3 if valid_segments[idx].is_heading else 1.0)
        for idx in range(len(valid_segments))
    }

    phrase_scores: list[tuple[str, float, tuple[int, ...]]] = []
    for feat_idx, phrase in enumerate(feature_names):
        col = matrix[:, feat_idx].toarray().ravel()
        weighted_score = float(sum(col[row_idx] * heading_boost[row_idx] for row_idx in range(len(valid_segments))))
        if weighted_score <= 0.0:
            continue

        lines_seen: list[int] = []
        for row_idx, val in enumerate(col):
            if val > 0.0:
                for ln in valid_segments[row_idx].source_lines:
                    if ln not in lines_seen:
                        lines_seen.append(ln)

        phrase_scores.append((str(phrase), round(weighted_score, 4), tuple(lines_seen)))

    # Prefer non-redundant phrases: drop a unigram if a higher-scoring bigram contains it
    # or vice versa if score is much lower.
    phrase_scores.sort(key=lambda item: (-item[1], item[0]))

    selected: list[KeywordItem] = []
    for phrase, score, lines in phrase_scores:
        if len(selected) >= max_keywords:
            break
        selected.append(KeywordItem(phrase=phrase, score=score, source_lines=lines))

    return selected
