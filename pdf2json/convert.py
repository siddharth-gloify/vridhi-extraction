"""
Orchestrator: PDF -> validated master-schema JSON.

Pipeline:
  1. extract.pdf_to_markdown   -- deterministic text + tables -> Markdown
  2. normalize.clean_markdown  -- repair doubled glyphs / whitespace
  3. llm.normalize_markdown    -- LLM fills the master schema (Pydantic-validated)
  4. deep-merge onto EMPTY_TEMPLATE so the result always has the full, canonically
     ordered key set even if the model omitted something.
"""

from __future__ import annotations

import copy
from typing import Any, Dict

from .extract import pdf_to_markdown
from .llm import normalize_markdown
from .normalize import clean_markdown
from .schema import ValuationReport, empty_template


def _deep_merge(template: Any, data: Any) -> Any:
    """Overlay ``data`` onto ``template`` without dropping template keys.

    Objects are merged key-by-key (template defines the canonical key set).
    Lists and scalars from ``data`` replace the template value as-is.
    """
    if isinstance(template, dict) and isinstance(data, dict):
        return {
            key: _deep_merge(template[key], data[key]) if key in data else template[key]
            for key in template
        }
    return data if data is not None else template


def merge_onto_template(data: Dict[str, Any]) -> Dict[str, Any]:
    """Merge LLM output onto the empty master template, then re-validate.

    The merge guarantees every top-level/nested object key exists; the final
    Pydantic pass additionally fills any keys missing from *list rows* (e.g. a
    sparse ``accommodation_details`` row) with ``null``, so the structure is
    identical down to every list element.
    """
    merged = _deep_merge(copy.deepcopy(empty_template()), data)
    return ValuationReport.model_validate(merged).model_dump()


def pdf_to_json(
    pdf_path: str,
    *,
    api_key: str | None = None,
    model: str | None = None,
    max_retries: int = 3,
) -> Dict[str, Any]:
    """Convert a valuation-report PDF into master-schema JSON."""
    markdown = clean_markdown(pdf_to_markdown(pdf_path))
    extracted = normalize_markdown(
        markdown, api_key=api_key, model=model, max_retries=max_retries
    )
    return merge_onto_template(extracted)
