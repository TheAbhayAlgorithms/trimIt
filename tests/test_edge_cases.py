"""Edge-case and hardening tests for Phase 8."""

from pathlib import Path
from pypdf import PdfWriter

from config import SummarizerConfig
from notes_summarizer.pipeline import summarize_file, summarize_text


def test_empty_and_whitespace_only_notes() -> None:
    """Empty or whitespace-only notes return a valid empty report without crashing."""
    for raw in ("", "   \n\n\t  "):
        report = summarize_text(raw)
        assert report.summary == ()
        assert report.key_points == ()
        assert report.action_items == ()
        assert report.decisions == ()
        assert report.keywords == ()
        assert report.warnings == ()


def test_one_line_note() -> None:
    """A single-line note produces a grounded 1-item summary."""
    report = summarize_text("Deploy hotfix v1.2.3 to production by Friday.", length="short")
    assert len(report.summary) == 1
    assert report.summary[0].source_lines == (1,)


def test_very_long_note_uses_chunking() -> None:
    """Very long notes (>10k chars) are chunked and summarized without errors."""
    lines = [
        f"Line {i}: Distributed consensus requires quorum agreement across replicas."
        if i % 5 != 0
        else f"# Section {i}"
        for i in range(1, 220)
    ]
    long_text = "\n".join(lines)
    assert len(long_text) > 10000

    cfg = SummarizerConfig(chunk_max_chars=1200, chunk_overlap_segments=1)
    report = summarize_text(long_text, config=cfg, length="medium")
    assert len(report.summary) == 5
    assert all(len(item.source_lines) >= 1 for item in report.summary)


def test_non_english_text_support() -> None:
    """Non-English (accented Latin / Spanish) notes tokenize and summarize cleanly."""
    spanish_notes = (
        "La reunión de arquitectura comenzó a las diez de la mañana.\n"
        "El equipo analizó la latencia de la base de datos y propuso índices nuevos.\n"
        "También revisamos el presupuesto del servidor para el próximo trimestre.\n"
        "Finalmente acordamos probar la nueva versión el viernes.\n"
    )
    cfg = SummarizerConfig(language="es")
    report = summarize_text(spanish_notes, config=cfg, length=2)
    assert len(report.summary) == 2
    assert len(report.keywords) > 0
    assert all(len(item.source_lines) >= 1 for item in report.summary)


def test_huge_multipage_pdf(tmp_path: Path) -> None:
    """A large 60-page PDF loads and summarizes cleanly without errors."""
    pdf_path = tmp_path / "huge.pdf"
    writer = PdfWriter()
    for _ in range(60):
        writer.add_blank_page(width=200, height=200)
    with pdf_path.open("wb") as f:
        writer.write(f)

    report = summarize_file(pdf_path)
    assert report.source == str(pdf_path)
    assert report.summary == ()
