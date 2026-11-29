"""Verify summary claims against source notes to flag unsupported details."""

from collections.abc import Sequence
from dataclasses import dataclass
import re

from notes_summarizer.preprocessing.segmenter import Segment
from notes_summarizer.preprocessing.tokenizer import normalize_tokens
from notes_summarizer.summarizers.base import SummaryItem

_NUMBER_RE = re.compile(r"(?<!\w)\d+(?:\.\d+)?%?(?!\w)")
_PROPER_NAME_RE = re.compile(r"\b[A-Z][a-z]{2,}\b")

_COMMON_SENTENCE_STARTERS: frozenset[str] = frozenset(
    {
        "The",
        "This",
        "That",
        "These",
        "Those",
        "There",
        "Here",
        "They",
        "We",
        "You",
        "Our",
        "Their",
        "After",
        "Before",
        "During",
        "Without",
        "With",
        "Every",
        "Many",
        "Some",
        "Most",
        "All",
        "Backend",
        "Frontend",
        "Mobile",
        "Customer",
        "Agreed",
        "Decided",
        "Going",
        "Remember",
        "Need",
        "Must",
    }
)


@dataclass(frozen=True)
class ClaimWarning:
    """Warning describing an unsupported number, name, or claim in a summary."""

    summary_text: str
    reason: str
    unsupported_tokens: tuple[str, ...]
    line_number: int | None


def check_unsupported_claims(
    summary_items: Sequence[SummaryItem],
    segments: list[Segment],
) -> list[ClaimWarning]:
    """Flag numbers, proper names, or claims in summary_items absent from the notes.

    Args:
        summary_items: Summary items to verify.
        segments: Original note segments.

    Returns:
        List of ClaimWarning objects for any suspicious or unsupported claims.
    """
    if not summary_items or not segments:
        return []

    source_text = " ".join(seg.text for seg in segments)
    source_lower = source_text.lower()
    source_numbers = set(_NUMBER_RE.findall(source_text))
    source_tokens = set(normalize_tokens(source_text))

    warnings: list[ClaimWarning] = []
    for item in summary_items:
        unsupported: list[str] = []

        for num in _NUMBER_RE.findall(item.text):
            if num not in source_numbers and num.rstrip("%") not in source_text:
                unsupported.append(num)

        for match in _PROPER_NAME_RE.finditer(item.text):
            word = match.group(0)
            if word in _COMMON_SENTENCE_STARTERS:
                continue
            if word.lower() not in source_lower:
                unsupported.append(word)

        item_tokens = set(normalize_tokens(item.text))
        overlap = (
            len(item_tokens & source_tokens) / len(item_tokens)
            if item_tokens
            else 0.0
        )

        if unsupported:
            warnings.append(
                ClaimWarning(
                    summary_text=item.text,
                    reason="Contains numbers or names not found in the source notes.",
                    unsupported_tokens=tuple(dict.fromkeys(unsupported)),
                    line_number=item.line_number,
                )
            )
        elif item_tokens and overlap < 0.2:
            warnings.append(
                ClaimWarning(
                    summary_text=item.text,
                    reason="Low lexical overlap with source notes.",
                    unsupported_tokens=(),
                    line_number=item.line_number,
                )
            )

    return warnings
