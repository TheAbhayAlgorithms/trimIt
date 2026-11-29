# Phase 4 Report: Structured Extractors

## 1. What I built
I built three rule-based extractors that turn raw note segments into structured Python objects: `action_items.py` for tasks (with owners, due dates, and completion status), `keywords.py` for key topics, and `decisions.py` for recorded decisions.

## 2. How it works
`action_items.py` checks each non-heading segment for checkboxes (`[ ]` or `[x]`), `TODO:` prefixes, or action phrases (`need to`, `must`, `will`, `follow up`, `remind me`). It then scans for an owner (`Priya will...` or `Maya: ...`) and a due date (`by Friday`, `tomorrow`, `12 Dec`). On `samples/meeting_notes.md`, line 15 becomes `ActionItem(owner='Priya', due_date='by Friday', completed=False)`. `keywords.py` uses TF-IDF 1-2 word n-grams with a 1.3x boost for headings, and `decisions.py` matches phrases like `decided`, `agreed`, and `going with`.

## 3. Files created or changed
- `src/notes_summarizer/extractors/action_items.py`: `ActionItem` dataclass and pattern extractor.
- `src/notes_summarizer/extractors/keywords.py`: `KeywordItem` dataclass and TF-IDF topic extractor.
- `src/notes_summarizer/extractors/decisions.py`: `DecisionItem` dataclass and decision matcher.
- `tests/test_extractors.py`: tests for all action patterns, keywords, and decisions.

## 4. How to run or test it
```bash
.venv/bin/pytest -v
```
Expected output: `17 passed`.

## 5. Decisions and trade-offs
I chose deterministic regex rules over an ML named-entity recognizer so extraction is fast, predictable, and 100% offline. Unusual date formats or lowercase names without colons are not detected as owners/dates.

## 6. What comes next
In Phase 5, I will add optional local LLM summarization via Ollama with an automatic fallback to TextRank.
