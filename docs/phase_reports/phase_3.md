# Phase 3 Report: Extractive Summarizer

## 1. What I built
I built `base.py` to define a common `Summarizer` interface and `SummaryResult` data structure, and `textrank.py` to implement an offline extractive summarizer using TF-IDF, cosine similarity, and PageRank.

## 2. How it works
TextRank treats every sentence or bullet as a node in a graph. First, it converts each segment into a TF-IDF vector (giving higher weight to important, less common words). Next, it measures how similar each pair of segments is using cosine similarity, and runs PageRank (`networkx.pagerank`) to find the most central segments. For `samples/meeting_notes.md`, it picks the top 3 (`"short"`) segments and sorts them back into their original line order.

## 3. Files created or changed
- `src/notes_summarizer/summarizers/base.py`: `Summarizer` ABC, `SummaryItem`, `SummaryResult`.
- `src/notes_summarizer/summarizers/textrank.py`: TF-IDF + cosine similarity + PageRank summarizer.
- `tests/test_summarizer.py`: 3 tests using `meeting_notes.md`, `study_notes.txt`, and `personal_notes.md`.

## 4. How to run or test it
```bash
.venv/bin/pytest -v
```
Expected output: `14 passed`.

## 5. Decisions and trade-offs
I excluded heading lines from summary candidates so summaries contain actual content rather than section titles, and kept `Summarizer` abstract so Phase 5's LLM summarizer can plug into the exact same interface.

## 6. What comes next
In Phase 4, I will build structured extractors for action items (with owners and due dates), keywords, and decisions.
