"""Command-line interface for the Notes Summarizer."""

import argparse
import json
import sys
from typing import Sequence

from config import SummarizerConfig
from notes_summarizer.pipeline import SummarizationReport, summarize_file, summarize_text


def _format_lines(lines: tuple[int, ...]) -> str:
    """Format source line numbers as a compact [L1, L2] tag."""
    if not lines:
        return "[L?]"
    return "[" + ", ".join(f"L{ln}" for ln in lines) + "]"


def format_report(report: SummarizationReport) -> str:
    """Render a SummarizationReport as human-readable terminal text."""
    parts: list[str] = [f"Source: {report.source} (method: {report.method})"]
    if report.is_fallback:
        parts.append("Note: Local LLM unavailable; used offline TextRank fallback.")

    if report.summary:
        parts.append("\nSUMMARY")
        for item in report.summary:
            parts.append(f"  - {item.text} {_format_lines(item.source_lines)}")

    if report.key_points:
        parts.append("\nKEY POINTS")
        for kp in report.key_points:
            parts.append(f"  - {kp.text} {_format_lines(kp.source_lines)}")

    if report.action_items:
        parts.append("\nACTION ITEMS")
        for action in report.action_items:
            status = "done" if action.completed else "open"
            meta: list[str] = [status]
            if action.owner:
                meta.append(f"owner: {action.owner}")
            if action.due_date:
                meta.append(f"due: {action.due_date}")
            parts.append(
                f"  - [{', '.join(meta)}] {action.task} {_format_lines(action.source_lines)}"
            )

    if report.decisions:
        parts.append("\nDECISIONS")
        for dec in report.decisions:
            parts.append(f"  - {dec.decision} {_format_lines(dec.source_lines)}")

    if report.keywords:
        parts.append("\nKEYWORDS")
        kw_str = ", ".join(f"{kw.phrase} {_format_lines(kw.source_lines)}" for kw in report.keywords)
        parts.append(f"  {kw_str}")

    if report.warnings:
        parts.append("\nWARNINGS")
        for warn in report.warnings:
            parts.append(f"  ! {warn.reason} ({', '.join(warn.unsupported_tokens)})")

    return "\n".join(parts)


def build_parser() -> argparse.ArgumentParser:
    """Build the CLI argument parser."""
    parser = argparse.ArgumentParser(
        prog="notes_summarizer",
        description="Offline-first, traceable Notes Summarizer.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    sum_parser = subparsers.add_parser("summarize", help="Summarize a note file or text.")
    sum_parser.add_argument("path", nargs="?", help="Path to .txt, .md, or .pdf file.")
    sum_parser.add_argument("--text", help="Raw text to summarize instead of a file.")
    sum_parser.add_argument(
        "--length",
        default="medium",
        help="Summary length: short, medium, long, or an integer (default: medium).",
    )
    sum_parser.add_argument(
        "--mode",
        default="all",
        choices=["all", "summary", "keypoints", "actions"],
        help="Output mode (default: all).",
    )
    sum_parser.add_argument("--use-llm", action="store_true", help="Try local Ollama LLM first.")
    sum_parser.add_argument("--model", default="llama3.2:3b", help="Ollama model tag.")
    sum_parser.add_argument("--json", action="store_true", help="Output JSON instead of text.")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """CLI entry point returning exit status code."""
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "summarize":
        if not args.path and not args.text:
            parser.error("Provide either a file path or --text.")

        cfg = SummarizerConfig(
            summary_length=str(args.length),
            use_llm=bool(args.use_llm),
            ollama_model=args.model,
        )
        if args.text is not None:
            report = summarize_text(args.text, config=cfg, length=args.length, mode=args.mode)
        else:
            report = summarize_file(args.path, config=cfg, length=args.length, mode=args.mode)

        if args.json:
            print(json.dumps(report.to_dict(), indent=2))
        else:
            print(format_report(report))
        return 0

    return 1


if __name__ == "__main__":
    sys.exit(main())
