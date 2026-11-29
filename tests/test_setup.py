"""Smoke tests verifying Phase 0 project setup and configuration."""

from pathlib import Path

from config import SummarizerConfig, resolve_sentence_count


def test_config_defaults() -> None:
    """Default SummarizerConfig values match expected offline-first settings."""
    cfg = SummarizerConfig()
    assert cfg.summary_length == "medium"
    assert cfg.language == "en"
    assert cfg.use_llm is False
    assert resolve_sentence_count("short") == 3
    assert resolve_sentence_count("medium") == 5
    assert resolve_sentence_count("long") == 8
    assert resolve_sentence_count(4) == 4


def test_sample_files_exist() -> None:
    """All three realistic sample note files exist and are non-empty."""
    samples_dir = Path(__file__).resolve().parent.parent / "samples"
    for filename in ("meeting_notes.md", "study_notes.txt", "personal_notes.md"):
        path = samples_dir / filename
        assert path.exists(), f"Missing sample file: {path}"
        assert path.read_text(encoding="utf-8").strip() != ""
