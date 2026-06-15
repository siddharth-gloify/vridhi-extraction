# Vridhi PDF → JSON Converter

Converts property **valuation reports** (for Vridhi Home Finance) into a single,
**fixed master JSON schema**. The same reports are produced by different agencies on
wildly different templates, but they carry the same data. This tool normalizes all of
them into one identical structure so downstream systems can rely on stable keys.

**Guarantees**

- Every output has the **exact same keys**, in the same nesting, for every PDF.
- Missing data is `null` — never a missing key.
- Multi-option cells (e.g. `Poor / Fair / **Good**`) resolve to the **selected** (bold)
  value only (`"Good"`), or `null` if nothing is selected.
- Values are kept **as written**, including units/currency (`"₹ 18,00,000"`, `"920"`, `"65%"`).

The canonical, fully-`null` skeleton lives in [`master_schema.json`](./master_schema.json).

## How it works

```
PDF ─▶ extract (PyMuPDF text+bold, pdfplumber tables) ─▶ Markdown
    ─▶ normalize (repair doubled glyphs / whitespace)
    ─▶ LLM normalize to master schema (OpenRouter, Pydantic-validated, with retries)
    ─▶ merge onto master template ─▶ master-schema JSON
```

Bold runs are preserved as `**...**` through extraction so the model can tell which
slash-list option was selected. Output is validated against the Pydantic models in
`pdf2json/schema.py` (the single source of truth) and then merged onto the empty
template, so the result always has the complete, canonically ordered key set.

## Install

```bash
python -m venv .venv && . .venv/Scripts/activate   # Windows
# source .venv/bin/activate                        # macOS/Linux
pip install -r requirements.txt
cp .env.example .env        # then put your OpenRouter key in .env
```

## Usage

```bash
# Convert one PDF (writes sample1.json next to it)
python -m pdf2json "sample-pdf/sample1.pdf"

# Choose the output path and model
python -m pdf2json "sample-pdf/sample2.pdf" -o out2.json --model anthropic/claude-sonnet-4.5

# Also dump the intermediate Markdown for debugging
python -m pdf2json "sample-pdf/sample3.pdf" --dump-markdown sample3.md
```

Configuration (via `.env` or environment):

- `OPENROUTER_API_KEY` — required.
- `OPENROUTER_MODEL` — optional, defaults to `google/gemini-2.5-flash`.

### Programmatic API

```python
from pdf2json import pdf_to_json

data = pdf_to_json("sample-pdf/sample1.pdf")   # -> dict matching the master schema
```

## Verifying schema consistency

After converting several PDFs, confirm they all share the master key set:

```bash
python -m pdf2json.check out1.json out2.json out3.json
```

It prints `OK` per file, or lists any missing/extra keys and exits non-zero.

## Project layout

```
pdf2json/
  schema.py      master schema (Pydantic v2) — single source of truth + EMPTY_TEMPLATE
  extract.py     PyMuPDF + pdfplumber -> Markdown (with bold markers)
  normalize.py   doubled-glyph / whitespace cleanup
  llm.py         OpenRouter normalization, schema-aware prompt, retry + validation
  convert.py     orchestrator (pdf_to_json) + merge-onto-template
  cli.py         `python -m pdf2json`
  check.py       `python -m pdf2json.check` structure verifier
master_schema.json   generated empty template (reference)
sample-pdf/          sample input PDFs
```

To regenerate `master_schema.json` after changing the schema:

```bash
python -c "import json; from pdf2json.schema import empty_template; \
open('master_schema.json','w',encoding='utf-8').write(json.dumps(empty_template(), indent=2, ensure_ascii=False))"
```
