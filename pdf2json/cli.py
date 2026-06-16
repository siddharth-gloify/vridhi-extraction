"""Command-line entrypoint: ``python -m pdf2json <pdf> [--output out.json]``."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from dotenv import find_dotenv, load_dotenv

from .convert import pdf_to_json
from .extract import pdf_to_markdown
from .normalize import clean_markdown


def _log(msg: str) -> None:
    print(f"[*] {msg}", file=sys.stderr, flush=True)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="pdf2json",
        description="Convert a Vridhi valuation-report PDF to master-schema JSON.",
    )
    parser.add_argument("pdf", help="Path to the input valuation PDF.")
    parser.add_argument(
        "--output",
        "-o",
        help="Path to write the JSON (default: <pdf stem>.json next to the PDF).",
    )
    parser.add_argument(
        "--model",
        help="Override the OpenRouter model (default: env OPENROUTER_MODEL or gemini-2.5-flash).",
    )
    parser.add_argument(
        "--dump-markdown",
        metavar="PATH",
        help="Also write the intermediate extracted Markdown to PATH (for debugging).",
    )
    parser.add_argument(
        "--max-retries",
        type=int,
        default=3,
        help="Max LLM validation retries (default: 3).",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    load_dotenv(find_dotenv(usecwd=True) or Path(__file__).parent.parent / ".env")
    args = build_parser().parse_args(argv)

    pdf_path = Path(args.pdf)
    if not pdf_path.exists():
        _log(f"Input PDF not found: {pdf_path}")
        return 1

    output_path = Path(args.output) if args.output else pdf_path.with_suffix(".json")

    if args.dump_markdown:
        _log("Extracting Markdown...")
        markdown = clean_markdown(pdf_to_markdown(str(pdf_path)))
        Path(args.dump_markdown).write_text(markdown, encoding="utf-8")
        _log(f"Wrote Markdown to {args.dump_markdown}")

    _log(f"Converting {pdf_path.name} ...")
    try:
        result = pdf_to_json(str(pdf_path), model=args.model, max_retries=args.max_retries)
    except Exception as exc:  # surface a clean message, non-zero exit
        _log(f"Conversion failed: {exc}")
        return 1

    output_path.write_text(
        json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    _log(f"Wrote JSON to {output_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
