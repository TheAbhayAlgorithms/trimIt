"""Automatic fallback between local Ollama LLM and offline TextRank."""

from config import SummarizerConfig
from notes_summarizer.llm.abstractive import OllamaSummarizer
from notes_summarizer.llm.ollama_client import OllamaClient, OllamaError
from notes_summarizer.preprocessing.segmenter import Segment
from notes_summarizer.summarizers.base import Summarizer, SummaryResult
from notes_summarizer.summarizers.textrank import TextRankSummarizer


class FallbackSummarizer(Summarizer):
    """Uses Ollama when enabled and available, silently falling back to TextRank."""

    def __init__(
        self,
        config: SummarizerConfig | None = None,
        client: OllamaClient | None = None,
    ) -> None:
        """Initialize both extractive and optional abstractive summarizers."""
        self.config = config or SummarizerConfig()
        self.textrank = TextRankSummarizer(self.config)
        self.client = client or OllamaClient(
            base_url=self.config.ollama_base_url,
            model=self.config.ollama_model,
            timeout=self.config.ollama_timeout_seconds,
        )
        self.ollama = OllamaSummarizer(self.config, client=self.client)

    def summarize(
        self,
        segments: list[Segment],
        num_sentences: int | str | None = None,
    ) -> SummaryResult:
        """Summarize using Ollama if enabled and reachable; otherwise use TextRank."""
        if not segments:
            return SummaryResult(items=(), method="textrank")

        if not self.config.use_llm:
            return self.textrank.summarize(segments, num_sentences=num_sentences)

        if self.client.is_available():
            try:
                result = self.ollama.summarize(segments, num_sentences=num_sentences)
                if result.items:
                    return result
            except OllamaError:
                pass

        fallback_result = self.textrank.summarize(segments, num_sentences=num_sentences)
        return SummaryResult(
            items=fallback_result.items,
            method=fallback_result.method,
            is_fallback=True,
        )
