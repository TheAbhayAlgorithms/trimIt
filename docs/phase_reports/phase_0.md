# Phase 0 Report: Project Setup

## 1. What I built
I created the project folder layout, an isolated Python virtual environment, and a pinned `requirements.txt` so the project works offline after installation. I also added a centralized `config.py` for settings like summary length and model name, plus three realistic sample note files (`meeting_notes.md`, `study_notes.txt`, `personal_notes.md`) and a smoke test.

## 2. How it works
`config.py` uses an immutable Python `dataclass` (`SummarizerConfig`) instead of global variables, so every module receives its settings explicitly. For example, `resolve_sentence_count("short")` maps `"short"` to `3` sentences, which later phases will use when summarizing `samples/meeting_notes.md`.

## 3. Files created or changed
- `pyproject.toml`: package metadata and pytest configuration.
- `requirements.txt`: pinned offline-ready dependencies.
- `config.py`: `SummarizerConfig` dataclass and length helper.
- `src/notes_summarizer/**/__init__.py`: package and subpackage markers.
- `samples/{meeting_notes.md,study_notes.txt,personal_notes.md}`: three test note files.
- `tests/test_setup.py`: initial config and sample-file smoke tests.
- `README.md`: initial project placeholder.

## 4. How to run or test it
```bash
.venv/bin/pytest -v
```
Expected output: `2 passed`.

## 5. Decisions and trade-offs
I placed the package under `src/notes_summarizer` using `pyproject.toml` so imports work cleanly without path hacks, and used Python 3.15's standard `venv`. No runtime NLP corpora are downloaded; all dependencies install as self-contained wheels.

## 6. What comes next
In Phase 1, I will build `loaders.py` and `cleaner.py` to load `.txt`, `.md`, `.pdf`, and pasted text while preserving original line numbers.
