"""Tests for Phase 5 optional Ollama LLM client, abstractive summarizer, and fallback."""

import json
import httpx

from config import SummarizerConfig
from notes_summarizer.ingestion.cleaner import clean_document
from notes_summarizer.ingestion.loaders import load_text
from notes_summarizer.llm.abstractive import OllamaSummarizer
from notes_summarizer.llm.fallback import FallbackSummarizer
from notes_summarizer.llm.ollama_client import OllamaClient
from notes_summarizer.preprocessing.segmenter import segment_lines


def _sample_segments():
    raw = (
        "Backend API latency dropped by 35% after connection pooling.\n"
        "Priya will fix the PDF export bug by Friday.\n"
        "We decided to delay dark mode until January 15.\n"
    )
    return segment_lines(clean_document(load_text(raw)))


def test_ollama_summarizer_with_mocked_http() -> None:
    """OllamaSummarizer sends strict grounded prompt and parses cited lines."""
    captured_payload: dict[str, object] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/api/tags":
            return httpx.Response(200, json={"models": [{"name": "llama3.2:3b"}]})
        if request.url.path == "/api/generate":
            captured_payload.update(json.loads(request.content.decode("utf-8")))
            return httpx.Response(
                200,
                json={
                    "response": (
                        "- Backend API latency dropped by 35%. [L1]\n"
                        "- Dark mode launch delayed until January 15. [L3]\n"
                    )
                },
            )
        return httpx.Response(404)

    transport = httpx.MockTransport(handler)
    client = OllamaClient(model="llama3.2:3b", transport=transport)
    summarizer = OllamaSummarizer(SummarizerConfig(use_llm=True), client=client)

    result = summarizer.summarize(_sample_segments(), num_sentences=2)
    assert result.method == "ollama:llama3.2:3b"
    assert len(result.items) == 2
    assert result.items[0].source_lines == (1,)
    assert result.items[1].source_lines == (3,)
    assert "Never invent details" in str(captured_payload["system"])


def test_fallback_uses_textrank_when_ollama_unavailable() -> None:
    """FallbackSummarizer silently falls back to TextRank when Ollama is down."""

    def failing_handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("Connection refused", request=request)

    transport = httpx.MockTransport(failing_handler)
    client = OllamaClient(transport=transport)
    cfg = SummarizerConfig(use_llm=True, summary_length=2)
    summarizer = FallbackSummarizer(cfg, client=client)

    result = summarizer.summarize(_sample_segments())
    assert result.method == "textrank"
    assert result.is_fallback is True
    assert len(result.items) == 2


def test_fallback_uses_textrank_directly_when_llm_disabled() -> None:
    """When use_llm is False, FallbackSummarizer uses TextRank without calling Ollama."""
    cfg = SummarizerConfig(use_llm=False, summary_length=2)
    summarizer = FallbackSummarizer(cfg)
    result = summarizer.summarize(_sample_segments())
    assert result.method == "textrank"
    assert result.is_fallback is False
    assert len(result.items) == 2
