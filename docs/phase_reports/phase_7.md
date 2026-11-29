# Phase 7 Report: Pipeline, CLI, API, and Web UI

## 1. What I built
I wired every module together in `pipeline.py` and exposed it through three interfaces: a command-line tool (`cli.py` / `__main__.py`), a FastAPI web server (`api.py`), and a clean single-page web UI (`web/index.html`, `app.js`, `styles.css`) with no database.

## 2. How it works
`summarize_document()` runs `clean_document` → `segment_lines` → `chunk_segments` (for long notes) → `FallbackSummarizer` → `ground_summary_items` → extractors (`action_items`, `decisions`, `keywords`) → `check_unsupported_claims`. Running `python -m notes_summarizer summarize samples/meeting_notes.md --length short --mode actions` prints each task with its owner, due date, and `[L16]`–`[L20]` line badges. The web UI sends pasted text to `POST /summarize` or uploaded files to `POST /summarize/file` and renders `[L...]` badges next to every result.

## 3. Files created or changed
- `src/notes_summarizer/pipeline.py`: `SummarizationReport` and `summarize_document/text/file`.
- `src/notes_summarizer/cli.py` & `__main__.py`: CLI entry point.
- `src/notes_summarizer/api.py`: FastAPI endpoints (`/health`, `/`, `/summarize`, `/summarize/file`).
- `web/{index.html,styles.css,app.js}`: single-page UI with paste, upload, length, and mode controls.
- `tests/test_pipeline_and_api.py`: end-to-end tests for pipeline, CLI, and FastAPI.

## 4. How to run or test it
```bash
.venv/bin/pytest -v
```
Expected output: `26 passed`.

## 5. Decisions and trade-offs
I split JSON (`POST /summarize`) and file upload (`POST /summarize/file`) into two FastAPI endpoints to keep request validation strict and clean, and stored zero state or database records.

## 6. What comes next
In Phase 8, I will harden edge cases (empty input, one-liners, very long notes, non-English text, huge PDFs) and write the full `README.md`.
