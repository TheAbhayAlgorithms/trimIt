# Notes Summarizer (`trimIt`)

Offline-first, traceable Notes Summarizer built in Python 3.11+ with extractive TextRank, optional local LLM support, and a FastAPI web interface.

## Key Features

- **Multi-Format Input**: Accepts raw pasted text, `.txt`, `.md`, and `.pdf` (`pypdf`) files.
- **Traceable Extractive Summarization**: Uses `scikit-learn` and `networkx` (TextRank) to produce summaries, key points, action items, and topics with source line numbers (`[L12]`).
- **Web API & UI**: FastAPI + Uvicorn backend (`src/notes_summarizer/api.py`) with static `web/` interface.

## Tech Stack

- **Language**: Python 3.11+
- **NLP & Web**: `scikit-learn`, `networkx`, `pypdf`, `fastapi`, `uvicorn`, `httpx`, `python-multipart`
- **Testing**: `pytest`

## Prerequisites

- Python 3.11+

## Installation & Running

```bash
git clone https://github.com/TheAbhayAlgorithms/trimIt.git
cd trimIt
pip install -r requirements.txt
uvicorn src.notes_summarizer.api:app --reload
```

## Tests

```bash
pytest
```

## Folder Structure

```text
.
├── docs/               # Documentation
├── samples/            # Sample input notes
├── src/                # notes_summarizer Python package and FastAPI entrypoint
├── tests/              # pytest test suite
├── web/                # Web frontend assets
├── config.py           # Runtime configuration
├── pyproject.toml      # Package metadata & pytest config
└── requirements.txt    # Python dependencies
```

## Design Decisions & Known Limitations

- **Local-only processing**: Runs offline without external LLM API keys by default.

## Contributing

1. Fork the repository and create a feature branch.
2. Run `pytest` before opening a pull request.
