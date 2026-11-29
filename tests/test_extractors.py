"""Tests for Phase 4 extractors: action items, keywords, and decisions."""

from pathlib import Path

from notes_summarizer.extractors.action_items import ActionItem, extract_action_items
from notes_summarizer.extractors.decisions import DecisionItem, extract_decisions
from notes_summarizer.extractors.keywords import KeywordItem, extract_keywords
from notes_summarizer.ingestion.cleaner import clean_document
from notes_summarizer.ingestion.loaders import load_file, load_text
from notes_summarizer.preprocessing.segmenter import segment_lines


def test_action_items_patterns_owners_and_due_dates() -> None:
    """Detects checkboxes, modal verbs, TODOs, owners, and due dates as structured objects."""
    raw = (
        "- [ ] Priya will fix the PDF export bug by Friday.\n"
        "- [x] Renewed car insurance policy.\n"
        "- Maya: follow up with legal tomorrow.\n"
        "- Jordan must share results by 12 Dec.\n"
        "- Remind me to call the dentist.\n"
        "TODO: Schedule post-mortem.\n"
    )
    segments = segment_lines(clean_document(load_text(raw, file_type="md")))
    actions = extract_action_items(segments)

    assert len(actions) == 6
    assert all(isinstance(a, ActionItem) for a in actions)

    assert actions[0].owner == "Priya"
    assert actions[0].due_date == "by Friday"
    assert actions[0].completed is False

    assert actions[1].completed is True

    assert actions[2].owner == "Maya"
    assert actions[2].due_date == "tomorrow"

    assert actions[3].owner == "Jordan"
    assert actions[3].due_date == "by 12 Dec"

    assert actions[4].owner is None
    assert "call the dentist" in actions[4].task

    assert actions[5].task == "Schedule post-mortem."


def test_keywords_extractor_on_study_notes() -> None:
    """Extracts relevant topics with scores and source line numbers."""
    sample = Path(__file__).resolve().parent.parent / "samples" / "study_notes.txt"
    segments = segment_lines(clean_document(load_file(sample)))
    keywords = extract_keywords(segments, max_keywords=5)

    assert len(keywords) == 5
    assert all(isinstance(k, KeywordItem) for k in keywords)
    assert all(len(k.source_lines) >= 1 and k.score > 0 for k in keywords)
    joined = " ".join(k.phrase for k in keywords)
    assert any(term in joined for term in ("raft", "leader", "consensus", "node"))


def test_decisions_extractor_on_meeting_notes() -> None:
    """Extracts decided/agreed/going-with statements with line numbers."""
    sample = Path(__file__).resolve().parent.parent / "samples" / "meeting_notes.md"
    segments = segment_lines(clean_document(load_file(sample)))
    decisions = extract_decisions(segments)

    assert len(decisions) == 3
    assert all(isinstance(d, DecisionItem) for d in decisions)
    assert "dark mode" in decisions[0].decision
    assert "PostgreSQL" in decisions[1].decision
    assert "2-week sprint" in decisions[2].decision
