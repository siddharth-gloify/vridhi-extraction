"""
LLM normalization: Markdown -> master-schema JSON via OpenRouter.

The model is handed the exact master-schema skeleton (generated from
``schema.py`` so the two never drift) and asked to fill it from the report
Markdown. Output is parsed and validated against :class:`ValuationReport`; on
failure the validation error is fed back and the call is retried.
"""

from __future__ import annotations

import json
import os
from typing import Any, Dict

from openai import OpenAI
from pydantic import ValidationError

from .schema import ValuationReport, empty_template

DEFAULT_MODEL = "google/gemini-2.5-flash"
_OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"


def _schema_skeleton() -> str:
    return json.dumps(empty_template(), indent=2, ensure_ascii=False)


SYSTEM_PROMPT = f"""You are a meticulous document-AI normalizer for property valuation \
reports. You convert a Markdown rendering of one report (page headers, text blocks, and \
GitHub-flavored tables) into a SINGLE JSON object that matches a fixed master schema.

Return EXACTLY this structure -- the same keys, in the same nesting, for every document:

{_schema_skeleton()}

RULES:
1. Output ONLY raw JSON (start with '{{', end with '}}'). No markdown fences, no comments.
2. Keep EVERY key shown above. If a value is not present in the source, use null. Never add \
keys that are not in the schema. Never drop keys.
3. SELECTED-OPTION FIELDS: many cells are slash-separated option lists where the chosen \
option is printed in bold and marked with **double asterisks** (e.g. \
"Poor / Fair / **Good**", "Flat / **INDEPENDENT HOUSE** / Plot"). Output ONLY the selected \
(bold) value, normalized to title/sentence case where it reads naturally \
(e.g. "Independent House", "Freehold", "Good", "Yes"). If NO option is bold, use null. \
NEVER output the whole slash list.
4. Preserve all other values EXACTLY as written, including units and currency symbols \
(e.g. "₹ 18,00,000", "920", "65%", "27.8 KM's", "Fe 500"). Do not convert or round numbers.
5. LIST FIELDS (documents_provided, remarks, notes, declaration): return arrays of strings. \
Split numbered/bulleted items into separate elements; strip the leading number/bullet. \
Use null if the section is absent.
6. TABLE SECTIONS (accommodation_details, area_details, material_at_site, \
stage_of_construction): return one array element per data row; use null for the whole array \
if the section is absent. plot_area_details and the valuation line_items keep their fixed \
object shape.
7. ndma_parameters: fill the object only if the report has an NDMA Parameters section; \
otherwise set the entire ndma_parameters value to null.
8. Repair obviously corrupted text where every character is duplicated \
(e.g. "RRAANNGGAARREEDDDDYY" -> "RANGAREDDY", "YYeess" -> "Yes").
9. IGNORE photograph/map/CDP image labels and captions (e.g. "ELEVATION VIEW 1", \
"ROAD VIEW 2", "INTERNAL PHOTO", "PROPERTY PHOTOGRAPHS", "MAP - SATELLITE VIEW"). Do not \
invent fields for them. Only carry genuine textual report data into the schema.
10. Do not hallucinate. If unsure, use null.
11. EXTRA DATA: If you find a data point that clearly exists in the report but has no \
matching schema key (e.g. a credential type or field label you have never seen), put it as \
a key-value string pair inside `additional_data` (e.g. \
{{"additional_data": {{"some_label": "value"}}}}). Do NOT place it at the root level.
12. property_category belongs inside application_details (never at the top level or \
elsewhere). Output its value exactly as written ("CAT B", "B", "Cat B", etc.)."""


def _build_client(api_key: str) -> OpenAI:
    return OpenAI(base_url=_OPENROUTER_BASE_URL, api_key=api_key)


def _strip_fences(text: str) -> str:
    text = text.strip()
    if text.startswith("```json"):
        text = text[7:]
    elif text.startswith("```"):
        text = text[3:]
    if text.endswith("```"):
        text = text[:-3]
    return text.strip()


def normalize_markdown(
    markdown: str,
    *,
    api_key: str | None = None,
    model: str | None = None,
    max_retries: int = 3,
) -> Dict[str, Any]:
    """Normalize report Markdown into validated master-schema JSON (a dict).

    Raises ``RuntimeError`` if no API key is configured, or the last
    encountered error if all retries fail validation.
    """
    api_key = api_key or os.getenv("OPENROUTER_API_KEY")
    if not api_key:
        raise RuntimeError("OPENROUTER_API_KEY is not set (env or argument).")
    model = model or os.getenv("OPENROUTER_MODEL", DEFAULT_MODEL)

    client = _build_client(api_key)
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {
            "role": "user",
            "content": "Markdown representation of the valuation report:\n\n" + markdown,
        },
    ]

    temperature = 0.0
    last_error: Exception | None = None
    raw = ""
    for attempt in range(1, max_retries + 1):
        response = client.chat.completions.create(
            model=model,
            messages=messages,
            temperature=temperature,
            response_format={"type": "json_object"},
        )
        raw = _strip_fences(response.choices[0].message.content or "")
        try:
            validated = ValuationReport.model_validate_json(raw)
            return validated.model_dump()
        except (json.JSONDecodeError, ValidationError) as exc:
            last_error = exc
            if attempt == max_retries:
                break
            temperature = min(0.2, temperature + 0.1)
            messages.append({"role": "assistant", "content": raw})
            messages.append(
                {
                    "role": "user",
                    "content": (
                        f"That output was invalid: {exc}. Return ONLY valid JSON that "
                        "matches the master schema exactly (all keys, correct nesting)."
                    ),
                }
            )

    raise RuntimeError(f"LLM output failed validation after {max_retries} attempts: {last_error}")
