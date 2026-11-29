# Phase 6 Report: Verification and Grounding

## 1. What I built
I built `grounding.py` to guarantee every summary line, key point, and action item carries valid source line numbers, and `checker.py` to flag any numbers, proper names, or claims in a summary that do not appear in the original notes.

## 2. How it works
If an LLM omits a `[L...]` citation, `ground_summary_items` compares the summary line against each note segment using normalized token overlap (Jaccard similarity) and attaches the best matching line numbers. Meanwhile, `check_unsupported_claims` extracts numbers (`90%`), capitalized names (`Alice`, `Mars`), and token overlap from each summary item and flags anything missing from the source text.

## 3. Files created or changed
- `src/notes_summarizer/verification/grounding.py`: line-number grounding and completeness check.
- `src/notes_summarizer/verification/checker.py`: `ClaimWarning` and unsupported-claim detector.
- `tests/test_verification.py`: tests for grounding inference, faithful summaries, and a deliberately wrong summary.

## 4. How to run or test it
```bash
.venv/bin/pytest -v
```
Expected output: `23 passed`.

## 5. Decisions and trade-offs
I used fast lexical and regex checks instead of a second LLM "judge" so verification stays instant, deterministic, and offline. Paraphrased synonyms with no shared keywords may trigger a low-overlap warning.

## 6. What comes next
In Phase 7, I will wire all modules together in `pipeline.py` and build the CLI, FastAPI server, and single-page web UI.
