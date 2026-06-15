"""
Deterministic PDF extraction -> Markdown.

Pulls text blocks (with bold detection) via PyMuPDF and tables via pdfplumber,
drops free text that lives inside a table's bounding box, then renders
everything to a single Markdown document ordered top-to-bottom per page.

Bold runs are wrapped in ``**...**``. This matters because in these valuation
templates the *selected* option of a slash-list (e.g. "Poor / Fair / **Good**")
is the one printed in bold -- preserving bold lets the normalizer pick it.

These reports lay almost everything out inside large tables, and pdfplumber
returns table cells as plain text with no font info. So we re-overlay bold onto
each cell by matching the bold PyMuPDF spans whose centre falls inside that
cell's bounding box.
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional, Tuple

import fitz  # PyMuPDF
import pdfplumber

# Treat a text block as "inside" a table if it falls within this many points of
# the table's bbox -- absorbs minor coordinate jitter between the two parsers.
_TABLE_PADDING_PT = 5.0

_BOLD_FONT_HINTS = ("bold", "heavy", "black", "demi", "semibold")

BoldSpan = Tuple[str, Tuple[float, float]]  # (text, (centre_x, centre_y))


def _span_is_bold(span: Dict[str, Any]) -> bool:
    flags = span.get("flags", 0)
    return bool(flags & 16) or any(
        hint in span.get("font", "").lower() for hint in _BOLD_FONT_HINTS
    )


def extract_text_blocks(page: "fitz.Page") -> List[Dict[str, Any]]:
    """Extract text blocks from a page, marking bold spans with ``**...**``."""
    blocks: List[Dict[str, Any]] = []
    text_page = page.get_text("dict", flags=fitz.TEXT_PRESERVE_WHITESPACE)

    for b in text_page.get("blocks", []):
        if b.get("type") != 0:  # skip images / non-text
            continue

        lines_text: List[str] = []
        for line in b.get("lines", []):
            parts: List[str] = []
            for span in line.get("spans", []):
                text = (span.get("text") or "").strip()
                if not text:
                    continue
                parts.append(f"**{text}**" if _span_is_bold(span) else text)
            if parts:
                lines_text.append(" ".join(parts))

        if lines_text:
            bbox = b.get("bbox", [0, 0, 0, 0])
            blocks.append(
                {
                    "text": "\n".join(lines_text).strip(),
                    "bbox": [round(c, 2) for c in bbox],
                }
            )
    return blocks


def bold_spans(page: "fitz.Page") -> List[BoldSpan]:
    """Return (text, centre) for every bold span on the page."""
    spans: List[BoldSpan] = []
    text_page = page.get_text("dict", flags=fitz.TEXT_PRESERVE_WHITESPACE)
    for b in text_page.get("blocks", []):
        if b.get("type") != 0:
            continue
        for line in b.get("lines", []):
            for span in line.get("spans", []):
                text = (span.get("text") or "").strip()
                if text and _span_is_bold(span):
                    x0, y0, x1, y1 = span["bbox"]
                    spans.append((text, ((x0 + x1) / 2, (y0 + y1) / 2)))
    return spans


def _wrap_bold(cell_text: str, cell_bbox: Optional[Tuple], spans: List[BoldSpan]) -> str:
    """Wrap, in ``cell_text``, the bold fragments located inside ``cell_bbox``."""
    if not cell_text or cell_bbox is None:
        return cell_text
    x0, top, x1, bottom = cell_bbox
    frags = {
        text
        for text, (cx, cy) in spans
        if x0 <= cx <= x1 and top <= cy <= bottom and text in cell_text
    }
    out = cell_text
    for frag in sorted(frags, key=len, reverse=True):
        if f"**{frag}**" in out:
            continue
        # Only wrap occurrences that are not already inside a bold run.
        out = re.sub(
            r"(?<!\*)" + re.escape(frag) + r"(?!\*)",
            lambda m: f"**{m.group(0)}**",
            out,
        )
    return out


def _extract_tables_for_page(page, spans: List[BoldSpan]) -> List[Dict[str, Any]]:
    tables: List[Dict[str, Any]] = []
    for t in page.find_tables():
        extracted = t.extract()
        rows_out: List[List[str]] = []
        for i, row in enumerate(t.rows):
            text_row = extracted[i] if i < len(extracted) else []
            cell_bboxes = row.cells
            out_row: List[str] = []
            for j, raw in enumerate(text_row):
                cell_text = "" if raw is None else raw.strip()
                bbox = cell_bboxes[j] if j < len(cell_bboxes) else None
                out_row.append(_wrap_bold(cell_text, bbox, spans))
            rows_out.append(out_row)
        tables.append({"bbox": [round(c, 2) for c in t.bbox], "rows": rows_out})
    return tables


def _is_inside_table(block_bbox: List[float], tables: List[Dict[str, Any]]) -> bool:
    bx0, by0, bx1, by1 = block_bbox
    for t in tables:
        tx0, ty0, tx1, ty1 = t["bbox"]
        if (
            bx0 >= tx0 - _TABLE_PADDING_PT
            and bx1 <= tx1 + _TABLE_PADDING_PT
            and by0 >= ty0 - _TABLE_PADDING_PT
            and by1 <= ty1 + _TABLE_PADDING_PT
        ):
            return True
    return False


def build_pages(pdf_path: str) -> List[Dict[str, Any]]:
    """Combine bold-annotated text blocks and tables into a per-page structure."""
    pages: List[Dict[str, Any]] = []
    doc = fitz.open(pdf_path)
    plumber = pdfplumber.open(pdf_path)
    try:
        for idx, fitz_page in enumerate(doc):
            spans = bold_spans(fitz_page)
            tables = _extract_tables_for_page(plumber.pages[idx], spans)
            text_blocks = [
                b
                for b in extract_text_blocks(fitz_page)
                if not _is_inside_table(b["bbox"], tables)
            ]
            pages.append(
                {"page_no": idx + 1, "text_blocks": text_blocks, "tables": tables}
            )
    finally:
        plumber.close()
        doc.close()
    return pages


def _table_to_markdown(rows: List[List[str]]) -> str:
    if not rows:
        return ""
    max_cols = max(len(r) for r in rows)
    padded = [
        [c.replace("\n", " ").strip() for c in (r + [""] * (max_cols - len(r)))]
        for r in rows
    ]
    lines = [
        "| " + " | ".join(padded[0]) + " |",
        "| " + " | ".join(["---"] * max_cols) + " |",
    ]
    lines += ["| " + " | ".join(r) + " |" for r in padded[1:]]
    return "\n".join(lines)


def pages_to_markdown(pages: List[Dict[str, Any]]) -> str:
    """Render pages to Markdown, ordering elements top-to-bottom by y-coordinate."""
    parts: List[str] = []
    for page in pages:
        parts.append(f"\n# Page {page['page_no']}\n")
        elements = [("text", b["bbox"][1], b) for b in page["text_blocks"]]
        elements += [("table", t["bbox"][1], t) for t in page["tables"]]
        elements.sort(key=lambda e: e[1])
        for el_type, _, el in elements:
            if el_type == "text":
                parts.append(f"\n{el['text']}\n")
            else:
                parts.append("\n" + _table_to_markdown(el["rows"]) + "\n")
    return "\n".join(parts)


def pdf_to_markdown(pdf_path: str) -> str:
    """Full deterministic step: PDF path -> Markdown string."""
    return pages_to_markdown(build_pages(pdf_path))
