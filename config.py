"""Centralized configuration for the Notes Summarizer."""

from dataclasses import dataclass


@dataclass(frozen=True)
class SummarizerConfig:
    """Immutable configuration settings for the Notes Summarizer.

    Attributes:
        summary_length: Preset length ('short', 'medium', 'long') or sentence count.
        language: ISO language code for stopword/text processing (default 'en').
        max_keywords: Maximum number of keywords/topics to extract.
        chunk_max_chars: Maximum characters per chunk when splitting long notes.
        chunk_overlap_segments: Number of overlapping segments between chunks.
        ollama_base_url: Base URL for the local Ollama HTTP server.
        ollama_model: Default local Ollama model tag (e.g., 'llama3.2:3b').
        ollama_timeout_seconds: HTTP timeout when calling Ollama.
        use_llm: Whether to attempt optional local LLM summarization.
    """

    summary_length: str = "medium"
    language: str = "en"
    max_keywords: int = 8
    chunk_max_chars: int = 2500
    chunk_overlap_segments: int = 1
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "llama3.2:3b"
    ollama_timeout_seconds: float = 30.0
    use_llm: bool = False


LENGTH_TO_SENTENCES: dict[str, int] = {
    "short": 3,
    "medium": 5,
    "long": 8,
}


def resolve_sentence_count(length: str | int) -> int:
    """Convert a length preset ('short', 'medium', 'long') or integer to a sentence count.

    Args:
        length: Either a preset name or a positive integer.

    Returns:
        Positive integer number of summary sentences to select.

    Raises:
        ValueError: If length is not a recognized preset or positive integer.
    """
    if isinstance(length, int) and not isinstance(length, bool):
        if length < 1:
            raise ValueError("Sentence count must be at least 1.")
        return length
    if isinstance(length, str):
        key = length.strip().lower()
        if key in LENGTH_TO_SENTENCES:
            return LENGTH_TO_SENTENCES[key]
        if key.isdigit() and int(key) >= 1:
            return int(key)
    raise ValueError(
        f"Invalid summary length {length!r}. Expected 'short', 'medium', 'long', or a positive integer."
    )
