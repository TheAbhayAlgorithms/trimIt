"""Abstractive summarizer backed by a local Ollama LLM."""

import re

from config import SummarizerConfig, resolve_sentence_count
from notes_summarizer.llm.ollama_client import OllamaClient
from notes_summarizer.preprocessing.segmenter import Segment
from notes_summarizer.summarizers.base import Summarizer, SummaryItem, SummaryResult

_SYSTEM_PROMPT = (
    "You are a precise note summarizer. "
    "Use ONLY information explicitly stated in the notes. "
    "Never invent details, names, dates, or numbers. "
    "Cite source line numbers in brackets like [L3] at the end of each bullet."
)

_LINE_TAG_RE = re.compile(r"\[L(\d+(?:\s*,\s*L?\d+)*)\]")
_BULLET_PREFIX_RE = re.compile(r"^\s*(?:[-*•]+|\d+[.)])\s*")


class OllamaSummarizer(Summarizer):
    """Abstractive summarizer using a local Ollama model via OllamaClient."""

    def __init__(
        self,
        config: SummarizerConfig | None = None,
        client: OllamaClient | None = None,
    ) -> None:
        """Initialize with SummarizerConfig and optional OllamaClient."""
        self.config = config or SummarizerConfig()
        self.client = client or OllamaClient(
            base_url=self.config.ollama_base_url,
            model=self.config.ollama_model,
            timeout=self.config.ollama_timeout_seconds,
        )

    def _build_prompt(self, segments: list[Segment], target_n: int) -> str:
        """Build a strictly grounded prompt from numbered note segments."""
        numbered_lines = "\n".join(f"[L{seg.line_number}] {seg.text}" for seg in segments)
        return (
            f"Summarize the following notes in at most {target_n} concise bullet points.\n"
            "Rules:\n"
            "- Use ONLY information present in the notes.\n"
            "- Never invent details, names, dates, or numbers.\n"
            "- End each bullet with the source line tag(s), e.g. [L4].\n\n"
            f"Notes:\n{numbered_lines}"
        )

    def _parse_response(self, raw_text: str, target_n: int) -> list[SummaryItem]:
        """Parse LLM bullet output into SummaryItem objects."""
        items: list[SummaryItem] = []
        for raw_line in raw_text.splitlines():
            cleaned = _BULLET_PREFIX_RE.sub("", raw_line).strip()
            if not cleaned:
                continue

            cited_lines: list[int] = []
            for match in _LINE_TAG_RE.finditer(cleaned):
                for num_str in re.findall(r"\d+", match.group(1)):
                    num = int(num_str)
                    if num not in cited_lines:
                        cited_lines.append(num)

            text_only = _LINE_TAG_RE.sub("", cleaned).strip()
            if not text_only:
                continue

            items.append(
                SummaryItem(
                    text=text_only,
                    score=1.0,
                    segment_index=None,
                    line_number=cited_lines[0] if cited_lines else None,
                    source_lines=tuple(cited_lines),
                )
            )
            if len(items) >= target_n:
                break
        return items

    def summarize(
        self,
        segments: list[Segment],
        num_sentences: int | str | None = None,
    ) -> SummaryResult:
        """Summarize segments using the configured local Ollama model."""
        if not segments:
            return SummaryResult(items=(), method=f"ollama:{self.client.model}")

        target_n = resolve_sentence_count(
            num_sentences if num_sentences is not None else self.config.summary_length
        )
        prompt = self._build_prompt(segments, target_n)
        raw_output = self.client.generate(prompt=prompt, system=_SYSTEM_PROMPT)
        items = self._parse_response(raw_output, target_n)
        return SummaryResult(
            items=tuple(items),
            method=f"ollama:{self.client.model}",
        )
