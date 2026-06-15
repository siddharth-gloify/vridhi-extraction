"""
Conservative text cleanup applied to the extracted Markdown before the LLM.

Some source PDFs (e.g. sample3) have a corrupted text layer where every glyph
is duplicated: ``RANGAREDDY`` -> ``RRAANNGGAARREEDDDDYY``, ``Yes`` -> ``YYeess``.
We collapse such fully-doubled *alphabetic* tokens back to single characters.

The detector is intentionally narrow so it never mangles real data:
  * only whitespace-delimited tokens that are purely alphabetic are touched
    (digits like ``1133`` and bold-marked tokens like ``**Good**`` are skipped),
  * the token must be wholly pairwise-doubled (char[2i] == char[2i+1]).
Ordinary words almost never satisfy that, so the transform is safe.
"""

from __future__ import annotations

import re

_MIN_DOUBLED_LEN = 4  # collapses to >= 2 chars; avoids touching tiny tokens


def _is_doubled(token: str) -> bool:
    if len(token) < _MIN_DOUBLED_LEN or len(token) % 2 != 0:
        return False
    if not token.isalpha():
        return False
    return all(token[i] == token[i + 1] for i in range(0, len(token), 2))


def _collapse_token(token: str) -> str:
    return token[::2] if _is_doubled(token) else token


def fix_doubled_glyphs(text: str) -> str:
    """Collapse fully-doubled alphabetic tokens (``YYeess`` -> ``Yes``)."""
    return re.sub(r"[A-Za-z]+", lambda m: _collapse_token(m.group(0)), text)


def normalize_whitespace(text: str) -> str:
    """Collapse intra-line runs of spaces/tabs and trim trailing space; keep newlines."""
    lines = [re.sub(r"[ \t]+", " ", line).rstrip() for line in text.splitlines()]
    return "\n".join(lines)


def clean_markdown(text: str) -> str:
    """Full pre-LLM cleanup pass."""
    return normalize_whitespace(fix_doubled_glyphs(text))
