# Notes Summarizer

An **offline-first, traceable Notes Summarizer** built in Python 3.11+.  
Takes raw pasted text, `.txt`, `.md`, or `.pdf` files and produces:
1. A short extractive (or optional local LLM) summary
2. Key points
3. Structured action items (task, owner, due date, completion status)
4. Keywords / topics & recorded decisions
5. **Exact source line numbers (`[L12]`)** for every output item

Everything runs **100% locally and free** — no paid APIs, no API keys, no database.

---

## Architecture

```mermaid
flowchart LR
    Input["Pasted Text / .txt / .md / .pdf"] --> Ingest["Ingestion (loaders.py, cleaner.py)"]
    Ingest --> Prep["Preprocessing (segmenter.py, tokenizer.py, chunker.py)"]
    Prep --> Sum["Summarizer (TextRank or Optional Ollama + Fallback)"]
    Prep --> Ext["Extractors (action_items.py, keywords.py, decisions.py)"]
    Sum --> Ver["Verification (grounding.py, checker.py)"]
    Ext --> Ver
    Ver --> Pipe["pipeline.py"]
    Pipe --> CLI["cli.py"]
    Pipe --> API["api.py (FastAPI)"]
    API --> UI["web/ (Single-Page UI)"]
```

---

## Installation

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pip install -e . --no-build-isolation --no-deps
```

### Optional: Local LLM via Ollama

The core works completely without an LLM using TF-IDF + TextRank. To enable optional local abstractive summarization:

```bash
# 1. Install Ollama (macOS: brew install ollama, or download from https://ollama.com)
# 2. Start the local server
ollama serve

# 3. Pull a small free instruct model (3B-8B)
ollama pull llama3.2:3b
```

If Ollama is not running, `FallbackSummarizer` silently falls back to `TextRankSummarizer`.

---

## Usage

### 1. Command Line (CLI)

```bash
# Summarize a markdown file (all sections)
python -m notes_summarizer summarize samples/meeting_notes.md

# Extract only action items with short summary setting
python -m notes_summarizer summarize samples/meeting_notes.md --length short --mode actions

# Summarize pasted text as JSON
python -m notes_summarizer summarize --text "Priya will fix the PDF bug by Friday." --json

# Use optional local Ollama LLM
python -m notes_summarizer summarize samples/study_notes.txt --use-llm --model llama3.2:3b
```

### 2. Web UI & FastAPI Server

```bash
uvicorn notes_summarizer.api:app --reload
```

Open `http://127.0.0.1:8000` in your browser to paste notes or upload `.txt`, `.md`, or `.pdf` files.

### 3. Python API

```python
from notes_summarizer.pipeline import summarize_file

report = summarize_file("samples/meeting_notes.md", length="short", mode="all")
for item in report.summary:
    print(item.text, item.source_lines)
```

---

## Running Tests

```bash
pytest -v
```

---

## How to Extend

- **Add a new summarizer**: Subclass `Summarizer` in `src/notes_summarizer/summarizers/base.py` and implement `summarize(segments, num_sentences) -> SummaryResult`.
- **Add a new file format**: Add a loader function in `src/notes_summarizer/ingestion/loaders.py` and register its extension in `SUPPORTED_EXTENSIONS`.
- **Add a new extractor**: Create a module in `src/notes_summarizer/extractors/` returning frozen dataclasses with `source_lines: tuple[int, ...]`, then wire it into `pipeline.py`.
