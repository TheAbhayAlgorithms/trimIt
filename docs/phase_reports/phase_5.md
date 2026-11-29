# Phase 5 Report: Optional Local LLM

## 1. What I built
I built an optional local LLM integration using Ollama: `ollama_client.py` talks to Ollama's local HTTP server, `abstractive.py` implements the same `Summarizer` interface as TextRank with a strict anti-hallucination prompt, and `fallback.py` automatically falls back to TextRank whenever Ollama is disabled or not running.

## 2. How it works
When `use_llm=True`, `FallbackSummarizer` checks `GET /api/tags` on `http://localhost:11434`. If Ollama responds, `OllamaSummarizer` sends numbered lines like `[L1] Backend API latency dropped by 35%...` with a system prompt instructing the model to never invent details and cite `[L...]` tags. If Ollama is unreachable, it silently runs `TextRankSummarizer` and sets `is_fallback=True`.

To install Ollama and pull a small local model (e.g. 3B):
```bash
# macOS: brew install ollama  (or download from ollama.com)
ollama serve
ollama pull llama3.2:3b
```

## 3. Files created or changed
- `src/notes_summarizer/llm/ollama_client.py`: synchronous `httpx` client with mockable transport.
- `src/notes_summarizer/llm/abstractive.py`: `OllamaSummarizer` with strict grounding prompt.
- `src/notes_summarizer/llm/fallback.py`: `FallbackSummarizer` bridging Ollama and TextRank.
- `tests/test_llm.py`: 3 tests using `httpx.MockTransport` (passes without Ollama installed).

## 4. How to run or test it
```bash
.venv/bin/pytest -v
```
Expected output: `20 passed`.

## 5. Decisions and trade-offs
I injected `httpx.BaseTransport` into `OllamaClient` so tests can mock HTTP calls cleanly without patching globals. Streaming is disabled (`stream=False`) to keep parsing simple and deterministic.

## 6. What comes next
In Phase 6, I will build `grounding.py` and `checker.py` to guarantee source line traceability and flag any unsupported claims.
