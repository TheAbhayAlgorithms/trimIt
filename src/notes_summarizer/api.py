"""FastAPI application exposing summarization endpoints and serving the web UI."""

from pathlib import Path
import sys
from tempfile import NamedTemporaryFile
from typing import Any

_SRC_DIR = str(Path(__file__).resolve().parent.parent)
_ROOT_DIR = str(Path(__file__).resolve().parent.parent.parent)
for _p in (_SRC_DIR, _ROOT_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from config import SummarizerConfig
from notes_summarizer.ingestion.loaders import SUPPORTED_EXTENSIONS
from notes_summarizer.pipeline import summarize_file, summarize_text

WEB_DIR = Path(__file__).resolve().parent.parent.parent / "web"

app = FastAPI(
    title="Notes Summarizer",
    description="Offline-first, traceable Notes Summarizer API.",
    version="0.1.0",
)

if WEB_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(WEB_DIR)), name="static")


class SummarizeRequest(BaseModel):
    """JSON payload for POST /summarize."""

    text: str = Field(..., description="Raw note text to summarize.")
    length: str | int = Field(default="medium", description="short, medium, long, or integer.")
    mode: str = Field(default="all", description="all, summary, keypoints, or actions.")
    use_llm: bool = Field(default=False, description="Whether to try local Ollama LLM.")
    model: str = Field(default="llama3.2:3b", description="Local Ollama model name.")


@app.get("/health")
def health() -> dict[str, str]:
    """Simple health-check endpoint."""
    return {"status": "ok"}


@app.get("/")
def serve_ui() -> FileResponse:
    """Serve the single-page web UI."""
    index_path = WEB_DIR / "index.html"
    if not index_path.exists():
        raise HTTPException(status_code=404, detail="Web UI not found.")
    return FileResponse(index_path)


@app.post("/summarize")
def summarize_json(payload: SummarizeRequest) -> dict[str, Any]:
    """Summarize pasted text and return a grounded JSON report."""
    cfg = SummarizerConfig(
        summary_length=str(payload.length),
        use_llm=payload.use_llm,
        ollama_model=payload.model,
    )
    try:
        report = summarize_text(
            payload.text,
            config=cfg,
            length=payload.length,
            mode=payload.mode,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return report.to_dict()


@app.post("/summarize/file")
async def summarize_uploaded_file(
    file: UploadFile = File(...),
    length: str = Form("medium"),
    mode: str = Form("all"),
    use_llm: bool = Form(False),
) -> dict[str, Any]:
    """Summarize an uploaded .txt, .md, or .pdf file."""
    filename = file.filename or "upload.txt"
    suffix = Path(filename).suffix.lower()
    if suffix not in SUPPORTED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type {suffix!r}. Supported: {', '.join(sorted(SUPPORTED_EXTENSIONS))}",
        )

    content = await file.read()
    with NamedTemporaryFile(suffix=suffix, delete=True) as tmp:
        tmp.write(content)
        tmp.flush()
        cfg = SummarizerConfig(summary_length=length, use_llm=use_llm)
        try:
            report = summarize_file(tmp.name, config=cfg, length=length, mode=mode)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    result = report.to_dict()
    result["source"] = filename
    return result
