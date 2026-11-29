# Phase 2 Report: Preprocessing

## 1. What I built
I built three preprocessing modules: `segmenter.py` to split notes into sentences and bullets with exact line numbers and character offsets, `tokenizer.py` to clean words down to their base forms without stopwords, and `chunker.py` to break long notes into overlapping chunks.

## 2. How it works
In `segmenter.py`, bullet points stay together as single units while regular paragraphs split on `.`, `!`, and `?`—skipping abbreviations like `e.g.` in `samples/study_notes.txt` (`"Terms act as a logical clock (e.g., a partitioned node)."`). `tokenizer.py` uses `scikit-learn`'s built-in English stopword list and lightweight suffix rules (`"policies"` → `"policy"`). `chunker.py` groups segments up to `max_chars` and carries over `overlap_segments` so context is not lost at boundaries.

## 3. Files created or changed
- `src/notes_summarizer/preprocessing/segmenter.py`: sentence/bullet splitter with offsets.
- `src/notes_summarizer/preprocessing/tokenizer.py`: offline tokenizer, stopword filter, lemmatizer.
- `src/notes_summarizer/preprocessing/chunker.py`: heading/size-aware chunker with overlap.
- `tests/test_preprocessing.py`: 4 tests for bullets, abbreviations, lemmatization, and chunking.

## 4. How to run or test it
```bash
.venv/bin/pytest -v
```
Expected output: `11 passed`.

## 5. Decisions and trade-offs
I avoided `nltk` runtime downloads so the tool stays 100% offline after `pip install`. The rule-based lemmatizer handles common English suffixes cleanly, though irregular words outside its small lookup table stay unchanged.

## 6. What comes next
In Phase 3, I will build the `Summarizer` base interface and the `TextRankSummarizer` using TF-IDF, cosine similarity, and PageRank.
