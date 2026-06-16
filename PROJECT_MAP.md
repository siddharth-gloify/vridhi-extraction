# Project Map — Vridhi PDF→JSON Extractor

## Purpose
One-time batch job: convert ~5000 Vridhi Home Finance property valuation PDFs into
structured JSON for database ingestion. Output is always the same 243-key structure
regardless of which agency template the PDF uses.

---

## Repository Layout

```
vridhi-pdf2json-poc/
│
├── CLAUDE.md               ← AI session context (auto-loaded by Claude Code)
├── PROJECT_MAP.md          ← this file
├── master_schema.json      ← GENERATED — full 243-key null template (do not edit by hand)
├── requirements.txt        ← PyMuPDF, pdfplumber, openai, pydantic, python-dotenv
├── .env                    ← OPENROUTER_API_KEY (gitignored)
│
├── pdf2json/               ← the package
│   ├── schema.py           ← SINGLE SOURCE OF TRUTH for output shape (edit this, not master_schema.json)
│   ├── extract.py          ← PDF → Markdown (PyMuPDF bold detection + pdfplumber tables)
│   ├── normalize.py        ← Markdown cleanup (glyph repair, whitespace)
│   ├── llm.py              ← OpenRouter LLM call + schema prompt + Pydantic retry loop
│   ├── convert.py          ← Orchestrator: calls extract→normalize→llm, deep-merges output
│   ├── cli.py              ← python -m pdf2json <pdf> -o <json>
│   ├── check.py            ← python -m pdf2json.check <json> — validates key structure
│   ├── __init__.py
│   └── __main__.py
│
├── sample-pdf/             ← 3 original sample PDFs (tracked in git)
├── new-samples/            ← 11 more samples
├── sample2/                ← 10 more samples
└── sample3/                ← 15 more samples
```

---

## Data Flow

```
PDF file
    │
    ▼  extract.py
Markdown string
  • Text blocks with bold spans wrapped as **text**
  • Tables as GitHub-Flavored Markdown
  • Bold = selected option in slash-lists (e.g. "Poor / Fair / **Good**")
    │
    ▼  normalize.py
Clean Markdown
  • Doubled-glyph corruption fixed (RRAANNGGAA → RANGA)
  • Whitespace collapsed
    │
    ▼  llm.py
Validated dict (raw LLM output)
  • System prompt embeds the full master_schema.json skeleton
  • Model: google/gemini-2.5-flash (OpenRouter), temperature=0
  • Pydantic validates; feeds error back and retries up to 3×
    │
    ▼  convert.py
Final JSON dict
  • Deep-merged onto EMPTY_TEMPLATE → all 243 keys always present
  • Final Pydantic re-validate
  • Unknown fields go to additional_data (never lost, never crashes)
```

---

## Schema Overview

**File:** `pdf2json/schema.py`
**Size:** 276 lines in `master_schema.json`, 243 keys total
**Built from:** 39+ PDFs across 10+ agency templates

### Top-Level Sections (28 total)

| Key | Type | Notes |
|-----|------|-------|
| `report_metadata` | object | report_for, report_title, report_type, reference_no, bov_reference_no, report_tracking_no + `valuer` object |
| `report_metadata.valuer` | object | Individual AND corporate valuer fields (company_name, company_type, ibbi_registration_no, chartered_engineer_no, etc.) |
| `application_details` | object | file/LAN/system no, dates, applicant name, owner name (informal + as per legal doc), property_category, loan_type, documents_provided |
| `location_details` | object | postal/legal/doc address, district, taluk, lat_long, latitude, longitude, pid_no, local_municipal_body_type |
| `property_overview` | object | address_matching, jurisdiction, property_holding_type, marketability, type_of_property, occupancy_status |
| `schedule_of_property` | object | as_per_legal_documents, as_per_site_visit, as_per_vao — each has north/east/west/south |
| `boundaries_matching` | string | |
| `property_identified` | string | |
| `approach_road_size` | string | |
| `pictures_in_e_khata_matching` | string | |
| `clarification_if_not_matching` | string | |
| `ndma_parameters` | object or null | null when report has no NDMA section. Contains BOTH structural-parameter fields (older templates) AND zone-checklist fields (newer templates) |
| `approved_plan_details` | object | sanction_plan_provided, layout/construction plan details, date_of_sanction, plan_validity, approving_authority, approved_usage, number_of_floors_in_building |
| `technical_details` | object | construction_quality, sanctioned_floors, actual_floors, construction_type, lift_available, no_of_lifts |
| `accommodation_details` | list or null | Per-floor rows: floor, no_of_rooms, no_of_kitchen, no_of_bathrooms, sanctioned_usage, actual_usage_and_remarks, occupancy_details |
| `completion_status` | object | percent_completed, percent_recommended |
| `property_age` | object | current_age, residual_age |
| `plot_area_details` | object | 3 sub-objects: as_per_documents, as_per_plan, as_per_site_visit — each has: east_to_west, east_to_west_northern_side, east_to_west_southern_side, north_to_south, north_to_south_eastern_side, north_to_south_western_side, east, west, north, south, area, area_sqyds, area_sqm, area_cents |
| `area_details` | list or null | Per-floor rows: floor, permissible_area, plan_bua, actual_area, carpet_area |
| `valuation` | object | See valuation breakdown below |
| `estimation_and_material_at_site` | object | estimation_cost_provided_by_customer, estimation_cost_status, extra_cost_for_internal_amenities, material_at_site (list), value_of_extra_amenities |
| `stage_of_construction` | list or null | Rows: description_of_structure, description_of_stage, percent_completed, percent_recommended, final_recommendations |
| `additional_checks` | object | approach_road, development_of_surrounding_areas, distances, electricity (+ meter_at_site + meter_no + distributor), water, sewer, any_demolition_threat |
| `remarks` | list or null | |
| `notes` | list or null | |
| `concerns` | list or null | Structured risk flags (distinct from remarks) |
| `declaration` | list or null | |
| `report_closing` | object | date, place, person_visited, person_visited_and_designation, person_visited_employee_code, report_done_by, signed_by, signing_authority_name/designation/employee_code, signature_date, approved_by_name/designation/employee_code |
| `additional_data` | dict or null | Catch-all: any field the LLM finds with no schema key lands here |

### Valuation Breakdown

```
valuation/
  line_items/
    land/               { area, rate, total_value }     ← Section A
    bua/                { area, rate, total_value }     ← Section B (single BUA)
    bua_existing/       { area, rate, total_value }     ← Section B (when split)
    bua_proposed/       { area, rate, total_value }     ← Section B (when split)
    bua_renovation/     { area, rate, total_value }     ← Section B (when split)
    finishing/          { area, rate, total_value }     ← finishing cost line
    depreciation/       { area, rate, total_value }
    car_parking/        { area, rate, total_value }
    amenities_other_charges/ { area, rate, total_value }
  approved_cost_of_construction_as_per_norms
  cost_of_construction
  proposed_cost_of_construction
  realizable_value                    ← A+B+C total
  realizable_value_on_date            ← realizable value at a specific date
  property_value_as_on_date           ← current stage value
  property_value_on_post_completion   ← value after full completion
  fair_market_value
  distress_value
  land_market_rate_range_min          ← market rate range (from remarks)
  land_market_rate_range_max
  government_value/
    rate_per_sqft
    rate_per_sqm
    total_value
```

---

## LLM Configuration

| Setting | Value |
|---------|-------|
| Provider | OpenRouter (`https://openrouter.ai/api/v1`) |
| Default model | `google/gemini-2.5-flash` |
| Temperature | `0.0` (deterministic) |
| Response format | `json_object` |
| Max retries | 3 (with Pydantic error feedback between retries) |
| Override | `OPENROUTER_MODEL` env var or `--model` CLI flag |

**Cost estimate for 5000 PDFs:** ~$15–30 at Gemini 2.5 Flash rates.

---

## Key Design Invariants

1. **Never edit `master_schema.json` by hand.** Edit `schema.py`, then run:
   ```bash
   python -c "import json; from pdf2json.schema import empty_template; \
     open('master_schema.json','w',encoding='utf-8').write(json.dumps(empty_template(),indent=2,ensure_ascii=False))"
   ```

2. **Bold font = selected option.** In slash-lists, the bolded word is the selected value.
   PyMuPDF detects bold spans and wraps them `**like this**`. LLM Rule 3 handles it.

3. **`additional_data` is the safety net.** Unknown fields go there. Nothing is dropped.
   If the same key appears in `additional_data` across hundreds of outputs, promote it to a
   schema field. Otherwise leave it there.

4. **All fields `Optional[...] = None`.** Required fields would cause failures on templates
   that omit them. Every field defaults to null.

5. **`extra="ignore"` on all Pydantic models.** New agency templates always introduce
   unseen fields. Validation passes; extras go to `additional_data`.

---

## Quick Commands

```bash
# Single PDF conversion
python -m pdf2json report.pdf -o output.json

# Debug: see what the Markdown looks like before LLM
python -m pdf2json report.pdf --dump-markdown debug.md -o output.json

# Validate output structure
python -m pdf2json.check output.json

# Regenerate master_schema.json after schema.py changes
python -c "import json; from pdf2json.schema import empty_template; \
  open('master_schema.json','w',encoding='utf-8').write(json.dumps(empty_template(),indent=2,ensure_ascii=False))"

# Check schema imports cleanly
python -c "from pdf2json.schema import ValuationReport; print('ok')"
```

---

## Pending Work

### Must-do before production
- [ ] End-to-end test: run one real PDF through the full pipeline, spot-check output
- [ ] Build `batch.py` for EC2/S3 batch processing

### Batch script requirements (when building)
- `boto3` S3 client: download from input bucket, upload to output bucket
- `ThreadPoolExecutor(max_workers=20)` — LLM calls are I/O-bound, threads are fine
- **Idempotency:** check `s3.head_object(output_key)` before processing — skip if exists
- **Error handling:** on failure write `{key}.error.json` with exception, don't crash pool
- **Secrets:** `OPENROUTER_API_KEY` from AWS Secrets Manager (not on disk)
- **S3 access:** IAM role on EC2 instance — no hardcoded credentials
- **Instance:** `t3.medium` Spot — cheap, restartable, I/O-bound workload
- **Throughput:** ~20 concurrent workers × ~6 sec/PDF = ~5000 PDFs in ~25 minutes

### Nice-to-have
- Add LLM system prompt guidance: when to use `bua` vs `bua_existing/proposed/renovation`
- Add guidance: `approved_by_*` vs `signing_authority_*` in `report_closing`
