# CLAUDE.md — Vridhi PDF→JSON Extractor

This file is auto-loaded by Claude Code at the start of every session.
Read this before touching any code or schema.

---

## What this project does

Converts Indian property valuation report PDFs (from 10+ different agency templates) into a
single fixed-structure JSON. Output always has the same 243 keys regardless of which agency
template the PDF came from. Missing values are `null`, never missing keys.

**Not a general-purpose PDF parser** — purpose-built for Vridhi Home Finance valuation reports.

---

## How to run a single PDF

```bash
# requires OPENROUTER_API_KEY in .env or environment
python -m pdf2json path/to/report.pdf -o output.json

# debug: dump extracted Markdown before LLM step
python -m pdf2json report.pdf --dump-markdown extracted.md -o output.json

# use a different model
python -m pdf2json report.pdf --model google/gemini-2.0-flash -o output.json

# verify an output JSON matches the master schema
python -m pdf2json.check output.json
```

---

## Environment

```
OPENROUTER_API_KEY=sk-or-...        # required
OPENROUTER_MODEL=google/gemini-2.5-flash  # optional, this is the default
```

Put these in a `.env` file at the project root (it is gitignored).

Dependencies: `pip install -r requirements.txt`
- `PyMuPDF>=1.24` — text + bold detection
- `pdfplumber>=0.11` — table extraction
- `openai>=1.40` — OpenRouter client (uses OpenAI-compatible API)
- `pydantic>=2.7` — schema validation
- `python-dotenv>=1.0` — .env loading

---

## Pipeline (how each file is used)

```
PDF
 │
 ├─ extract.py       pdf_to_markdown()
 │                   PyMuPDF: reads text, detects BOLD spans → wraps as **text**
 │                   pdfplumber: extracts tables → Markdown table syntax
 │                   Bold wrapping is critical: selected option in slash-lists is bold
 │                   e.g. "Poor / Fair / **Good**" → LLM knows "Good" is selected
 │                   Output: one Markdown string
 │
 ├─ normalize.py     clean_markdown()
 │                   Repairs doubled-glyph corruption: RRAANNGGAA → RANGA
 │                   Collapses whitespace
 │                   Output: cleaned Markdown string
 │
 ├─ llm.py           normalize_markdown()
 │                   Embeds full master_schema.json skeleton in system prompt
 │                   LLM: fill every key, use null if absent, bold = selected option
 │                   OpenRouter (default: google/gemini-2.5-flash), temperature=0
 │                   Pydantic-validates response; feeds error back and retries (max 3x)
 │                   Output: validated dict
 │
 ├─ convert.py       pdf_to_json()  ← main entry point for programmatic use
 │                   Orchestrates extract → normalize → llm
 │                   Deep-merges LLM output onto EMPTY_TEMPLATE
 │                   Guarantees ALL 243 keys present even if LLM missed some
 │                   Final Pydantic re-validate
 │                   Output: complete master-schema JSON dict
 │
 └─ cli.py           python -m pdf2json  ← user-facing entry point
                     Writes JSON to file, optional --dump-markdown for debug
```

**Other files:**
- `schema.py` — single source of truth for shape. Pydantic v2 models + `empty_template()`.
  **Everything derives from here. Never edit `master_schema.json` by hand.**
- `master_schema.json` — pre-generated from `schema.py`. Embedded in LLM prompt.
  **Regenerate after any schema change:**
  ```bash
  python -c "import json; from pdf2json.schema import empty_template; \
    open('master_schema.json','w',encoding='utf-8').write(json.dumps(empty_template(),indent=2,ensure_ascii=False))"
  ```
- `check.py` — structural verifier. Run on output JSONs to confirm key conformance.

---

## Schema — LOCKED

Built from 45+ PDFs across 4 sample folders and 10+ agencies. **Do not add fields unless
a new field appears in multiple real PDFs and cannot go in `additional_data`.**

**Key principle:** Any field the LLM finds that has no schema key goes into:
```json
"additional_data": { "some_label": "some_value" }
```
This is LLM Rule 11 in the system prompt. Nothing is lost, nothing crashes.

**Current size:** 276 lines, 243 keys across 28 top-level sections.

### Schema sections at a glance

| Section | Key fields |
|---------|-----------|
| `report_metadata` | report_for, report_title, report_type, reference_no, bov_reference_no, report_tracking_no |
| `report_metadata.valuer` | name, qualification, registration_id, address, email, phone, mobile, company_name, company_type, govt_registered_valuer_no, chartered_engineer_no, institution_of_valuers_no, registered_valuer_income_tax_no, municipal_licensed_engineer_no, iov_membership_no, ibbi_registration_no |
| `application_details` | file_lan_system_no, date_of_initiate/visit/report, name_of_applicant, name_of_property_owner, name_of_property_owner_as_per_legal_document, property_category, loan_type, documents_provided |
| `location_details` | postal_address, locality_name, district, taluk, landmark_nearby, lat_long, latitude, longitude, legal_address, pid_no, local_municipal_body_type |
| `property_overview` | address_matching, jurisdiction, property_holding_type, marketability, type_of_property, occupancy_status |
| `schedule_of_property` | as_per_legal_documents, as_per_site_visit, as_per_vao (each: north/east/west/south) |
| `ndma_parameters` | structural format (nature_of_building_wing, structure_type, concrete_grade, seismic_zone …) AND zone-checklist format (flood_zone, cyclone_zone, landslide_prone_zone, cr_zone, demolition_zone_risk, property_follows_ndma_guidelines) — both coexist |
| `approved_plan_details` | sanction_plan_provided, layout/construction_plan_details, date_of_sanction, plan_validity, approving_authority, approved_usage, number_of_floors_in_building |
| `technical_details` | construction_quality, sanctioned_floors, actual_floors, construction_type, lift_available, no_of_lifts |
| `accommodation_details` | list of: floor, no_of_rooms, no_of_kitchen, no_of_bathrooms, sanctioned_usage, actual_usage_and_remarks, occupancy_details |
| `plot_area_details` | 3 sub-objects (as_per_documents/plan/site_visit), each with: east_to_west, east_to_west_northern_side, east_to_west_southern_side, north_to_south, north_to_south_eastern_side, north_to_south_western_side, east, west, north, south, area, area_sqyds, area_sqm, area_cents |
| `area_details` | list of: floor, permissible_area, plan_bua, actual_area, carpet_area |
| `valuation.line_items` | land, bua, bua_existing, bua_proposed, bua_renovation, finishing, depreciation, car_parking, amenities_other_charges (each: area, rate, total_value) |
| `valuation` | approved_cost_of_construction_as_per_norms, cost_of_construction, proposed_cost_of_construction, realizable_value, realizable_value_on_date, property_value_as_on_date, property_value_on_post_completion, fair_market_value, distress_value, land_market_rate_range_min/max |
| `valuation.government_value` | rate_per_sqft, rate_per_sqm, total_value |
| `estimation_and_material_at_site` | estimation_cost_provided_by_customer, estimation_cost_status, extra_cost_for_internal_amenities, material_at_site (list: description, rs_per_sqft, qty, total_value), value_of_extra_amenities |
| `stage_of_construction` | list of: description_of_structure, description_of_stage, percent_completed, percent_recommended, final_recommendations |
| `additional_checks` | approach_road_to_property, development_of_surrounding_areas, distance_from_branch/city_center/corporation_limits, electricity, electricity_distributor, electricity_meter_no_at_site, electricity_meter_at_site, water_supply, water_distributor, sewer_provision, sewer_line_connected_to_main_sewer, any_demolition_threat |
| `report_closing` | date, place, person_visited, person_visited_and_designation, person_visited_employee_code, report_done_by, signed_by, signing_authority_name/designation/employee_code, signature_date, approved_by_name, approved_by_designation, approved_by_employee_code |
| top-level lists | `remarks`, `notes`, `concerns`, `declaration` — all `Optional[List[str]]` |
| `additional_data` | catch-all `Optional[Dict[str, Any]]` for any field with no schema key |

---

## Key design decisions (don't re-litigate these)

1. **LLM is necessary.** 10+ agencies use different label names for the same semantic field.
   Pure Python label-matching would need a per-agency lookup table that breaks on every new
   agency. The LLM handles semantic normalization.

2. **Bold = selected option.** PyMuPDF detects bold font spans and wraps them `**like this**`.
   In slash-lists ("Poor / Fair / **Good**"), the bold word is the selected value. The LLM
   knows this from Rule 3 in the system prompt. Never change the bold wrapping logic.

3. **EMPTY_TEMPLATE + deep-merge.** LLM output is merged onto a fully-null template so
   every output has identical key structure regardless of what the LLM returned. Implemented
   in `convert.py:_deep_merge()`.

4. **`extra="ignore"` on all models.** New agency templates always have unseen fields.
   `extra="ignore"` means Pydantic validates known keys and silently ignores unknown ones.
   Unknown data is captured separately via `additional_data`.

5. **All fields `Optional[...] = None`.** Never use required fields. A field absent in a
   report is `null`, never a validation failure.

6. **`master_schema.json` is a generated artifact.** Never edit it directly. Always edit
   `schema.py` then regenerate. The JSON is embedded in the LLM system prompt via
   `llm.py:_schema_skeleton()`.

---

## LLM system prompt rules summary (llm.py)

12 rules embedded in the system prompt. Key ones:
- Rule 3: Bold `**X**` in slash-lists → output only `X` (the selected option)
- Rule 7: `ndma_parameters` → fill if section present, else `null` for the whole object
- Rule 10: Do not hallucinate — if unsure, use `null`
- Rule 11: Unknown field → put in `additional_data`, not root level
- Rule 12: `property_category` always in `application_details`

---

## What's NOT done yet

- [ ] End-to-end conversion on a real PDF has not been tested in this repo yet
- [ ] Batch processing script (EC2/S3) not built yet

### Batch architecture (when you build it)

```python
# Key points:
# - boto3 S3 client, ThreadPoolExecutor(max_workers=20)
# - Check s3.head_object() before processing — skip if output already exists (idempotency)
# - On error: write {key}.error.json to S3 with exception message, don't crash the pool
# - API key: AWS Secrets Manager (not .env on EC2)
# - S3 access: IAM role on EC2 instance (no hardcoded credentials)
# - Instance: t3.medium Spot — workload is I/O-bound (API calls), not CPU
# - Cost estimate: ~$15–30 LLM cost for 5000 PDFs at gemini-2.5-flash rates
```

---

## Sample PDFs (for testing)

```
sample-pdf/     3 PDFs  (Greenfinch, Black Olive, Saadhana — original set)
new-samples/   11 PDFs  (various agencies)
sample2/       10 PDFs  (various agencies)
sample3/       15 PDFs  (various agencies)
```

All 39 PDFs were read and their fields incorporated into the schema.
