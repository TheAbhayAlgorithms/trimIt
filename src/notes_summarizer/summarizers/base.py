"""Abstract base interface and result models for all summarizers."""

from abc import ABC, abstractmethod
from dataclasses import dataclass

from notes_summarizer.preprocessing.segmenter import Segment


@dataclass(frozen=True)
class SummaryItem:
    """A single output line in a summary, linked to its source lines."""

    text: str
    score: float
    segment_index: int | None
    line_number: int | None
    source_lines: tuple[int, ...]


@dataclass(frozen=True)
class SummaryResult:
    """Structured output returned by any Summarizer implementation."""

    items: tuple[SummaryItem, ...]
    method: str
    is_fallback: bool = False


class Summarizer(ABC):
    """Abstract interface implemented by extractive and abstractive summarizers."""

    @abstractmethod
    def summarize(
        self,
        segments: list[Segment],
        num_sentences: int | str | None = None,
    ) -> SummaryResult:
        """Produce a summary from preprocessed segments.

        Args:
            segments: Ordered list of Segment objects from the note.
            num_sentences: Optional override for summary length ('short', 'medium',
                'long', or an integer count).

        Returns:
            SummaryResult containing ordered SummaryItem entries.
        """
