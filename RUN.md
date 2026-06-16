# RUN.md — Run Guide

**PWD:** `C:\Users\siddh\Developer\vridhi-extractor-global\vridhi-pdf2json-poc`

Prerequisites: Python 3.13, all packages installed (`pip install -r requirements.txt`), `.env` with `OPENROUTER_API_KEY`.

---

## 1. Convert a single PDF

```powershell
python -m pdf2json "sample-pdf/sample1.pdf" -o output.json
```

Output goes to `output.json`. Terminal shows:
```
[*] Converting sample1.pdf ...
[*] Wrote JSON to output.json
```

---

## 2. Debug — see what the LLM receives

```powershell
python -m pdf2json "sample-pdf/sample1.pdf" --dump-markdown extracted.md -o output.json
```

Opens `extracted.md` to inspect the Markdown before the LLM sees it. Use this if output looks wrong.

---

## 3. Use a different model

```powershell
python -m pdf2json "sample-pdf/sample1.pdf" -o output.json --model google/gemini-2.0-flash
```

Or set permanently in `.env`:
```
OPENROUTER_MODEL=google/gemini-2.0-flash
```

---

## 4. Validate output structure

```powershell
python -m pdf2json.check output.json
```

Expected: `OK   output.json`

Multiple files at once:
```powershell
python -m pdf2json.check out1.json out2.json out3.json
```

---

## 5. Batch — convert all PDFs in a folder

```powershell
mkdir output
Get-ChildItem "sample-pdf" -Filter "*.pdf" | ForEach-Object {
    python -m pdf2json $_.FullName -o ("output\" + $_.BaseName + ".json")
}
```

---

## 6. Regenerate master_schema.json (only after editing schema.py)

```powershell
python -c "import json; from pdf2json.schema import empty_template; open('master_schema.json','w',encoding='utf-8').write(json.dumps(empty_template(),indent=2,ensure_ascii=False))"
```

---

## 7. Health check

```powershell
python -c "from pdf2json.schema import ValuationReport; print('ok')"
```

---

## All CLI flags

```
python -m pdf2json <pdf> [options]

  <pdf>                   Path to input PDF (required)
  -o, --output <path>     Output JSON path (default: same folder as PDF, .json extension)
  --model <model>         OpenRouter model override
  --dump-markdown <path>  Save intermediate Markdown for debugging
  --max-retries <n>       LLM retry attempts on validation failure (default: 3)
```

---

## First test to run

```powershell
python -m pdf2json "sample-pdf/sample1.pdf" -o test_output.json
python -m pdf2json.check test_output.json
```

Then open `test_output.json` and spot-check:
- `application_details.property_category`
- `valuation.realizable_value`
- `report_closing.person_visited`
