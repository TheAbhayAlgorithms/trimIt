# Phase 1 Report: Ingestion

## 1. What I built
I built `loaders.py` to read pasted text, `.txt`, `.md`, and `.pdf` files, and `cleaner.py` to tidy up messy formatting while keeping every line's original line number. Each raw line is wrapped in a `SourceLine` object, and each cleaned line becomes a `CleanedLine` object that remembers where it came from.

## 2. How it works
`loaders.py` splits input into numbered lines (`1, 2, 3...`). Then `cleaner.py` removes blank lines, strips markdown symbols (`#`, `**`, links), and detects headings and bullets. For PDFs, if line 12 ends mid-sentence and line 13 starts lowercase, `cleaner.py` joins them and records `source_lines=(12, 13)`. On `samples/meeting_notes.md`, `- [ ] Priya will fix...` keeps `is_bullet=True` and `line_number=15`.

## 3. Files created or changed
- `src/notes_summarizer/ingestion/loaders.py`: loads text, `.txt`, `.md`, and `.pdf`.
- `src/notes_summarizer/ingestion/cleaner.py`: normalizes whitespace, markdown noise, and PDF wraps.
- `tests/test_ingestion.py`: 5 tests for messy markdown, PDF wraps, and error handling.

## 4. How to run or test it
```bash
.venv/bin/pytest -v
```
Expected output: `7 passed`.

## 5. Decisions and trade-offs
I used `pypdf` because it is pure Python and offline-friendly, and preserved `[ ]` / `[x]` checkboxes in cleaned bullets so Phase 4 can detect action items. Complex multi-column PDF layouts are not reordered.

## 6. What comes next
In Phase 2, I will build `segmenter.py`, `tokenizer.py`, and `chunker.py` to split notes into traceable segments and chunks.
