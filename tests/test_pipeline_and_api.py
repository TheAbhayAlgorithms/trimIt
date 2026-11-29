"""Tests for Phase 7: pipeline, CLI, FastAPI endpoints, and web UI."""

import json
from pathlib import Path
from fastapi.testclient import TestClient

from notes_summarizer.api import app
from notes_summarizer.cli import main as cli_main
from notes_summarizer.pipeline import summarize_file

SAMPLES_DIR = Path(__file__).resolve().parent.parent / "samples"


def test_pipeline_summarize_file_all_modes() -> None:
    """Pipeline produces grounded summary, key points, actions, decisions, and keywords."""
    report = summarize_file(SAMPLES_DIR / "meeting_notes.md", length="short", mode="all")
    assert report.method == "textrank"
    assert len(report.summary) == 3
    assert len(report.key_points) >= 3
    assert len(report.action_items) >= 4
    assert len(report.decisions) == 3
    assert len(report.keywords) > 0
    assert all(len(item.source_lines) >= 1 for item in report.summary)


def test_cli_summarize_actions_json(capsys) -> None:
    """CLI runs `summarize <file> --length short --mode actions --json` cleanly."""
    exit_code = cli_main(
        [
            "summarize",
            str(SAMPLES_DIR / "meeting_notes.md"),
            "--length",
            "short",
            "--mode",
            "actions",
            "--json",
        ]
    )
    assert exit_code == 0
    captured = capsys.readouterr()
    payload = json.loads(captured.out)
    assert payload["summary"] == []
    assert len(payload["action_items"]) >= 4


def test_api_health_ui_and_summarize_endpoints() -> None:
    """FastAPI serves health, web UI, POST /summarize, and POST /summarize/file."""
    client = TestClient(app)

    assert client.get("/health").json() == {"status": "ok"}

    ui_resp = client.get("/")
    assert ui_resp.status_code == 200
    assert "Notes Summarizer" in ui_resp.text

    post_resp = client.post(
        "/summarize",
        json={
            "text": "Backend latency dropped 35%.\n- [ ] Priya will fix PDF bug by Friday.",
            "length": "short",
            "mode": "all",
        },
    )
    assert post_resp.status_code == 200
    data = post_resp.json()
    assert len(data["summary"]) >= 1
    assert len(data["action_items"]) == 1
    assert data["action_items"][0]["owner"] == "Priya"

    sample_bytes = (SAMPLES_DIR / "study_notes.txt").read_bytes()
    file_resp = client.post(
        "/summarize/file",
        files={"file": ("study_notes.txt", sample_bytes, "text/plain")},
        data={"length": "short", "mode": "summary"},
    )
    assert file_resp.status_code == 200
    file_data = file_resp.json()
    assert file_data["source"] == "study_notes.txt"
    assert len(file_data["summary"]) == 3
