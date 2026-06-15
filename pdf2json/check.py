"""
Structure verifier: confirm output JSON files share the master schema's key set.

Usage::

    python -m pdf2json.check out1.json out2.json out3.json

For each file it checks that every object has exactly the master schema's keys
(recursively). List elements are checked against the schema's row shape. Reports
any missing/extra keys; exits non-zero if any file diverges.
"""

from __future__ import annotations

import json
import sys
from typing import Any, List

from .schema import empty_template

# Schema row shapes for list-valued sections, by dotted path.
_ROW_SHAPES = {
    "accommodation_details": "AccommodationRow",
    "area_details": "AreaDetailRow",
    "estimation_and_material_at_site.material_at_site": "MaterialAtSiteRow",
    "stage_of_construction": "StageOfConstructionRow",
}


def _row_template(model_name: str) -> dict:
    """Build the full key set for one list-row model (e.g. ``AccommodationRow``)."""
    from . import schema as _schema

    return getattr(_schema, model_name)().model_dump()


def _check_node(template: Any, data: Any, path: str, errors: List[str]) -> None:
    if isinstance(template, dict):
        if not isinstance(data, dict):
            errors.append(f"{path or '<root>'}: expected object, got {type(data).__name__}")
            return
        missing = set(template) - set(data)
        extra = set(data) - set(template)
        for key in sorted(missing):
            errors.append(f"{path}.{key}".lstrip(".") + ": missing key")
        for key in sorted(extra):
            errors.append(f"{path}.{key}".lstrip(".") + ": unexpected key")
        for key in template:
            if key in data:
                _check_node(template[key], data[key], f"{path}.{key}".lstrip("."), errors)
        return

    # List-valued sections: each present row must match the row template.
    if path in _ROW_SHAPES and isinstance(data, list):
        row_tmpl = _row_template(_ROW_SHAPES[path])
        for i, row in enumerate(data):
            _check_node(row_tmpl, row, f"{path}[{i}]", errors)


def check_file(file_path: str) -> List[str]:
    template = empty_template()
    data = json.loads(open(file_path, "r", encoding="utf-8").read())
    errors: List[str] = []
    _check_node(template, data, "", errors)
    return errors


def main(argv: List[str] | None = None) -> int:
    argv = argv if argv is not None else sys.argv[1:]
    if not argv:
        print("usage: python -m pdf2json.check <out.json> [...]", file=sys.stderr)
        return 2

    ok = True
    for file_path in argv:
        errors = check_file(file_path)
        if errors:
            ok = False
            print(f"FAIL {file_path}")
            for e in errors:
                print(f"  - {e}")
        else:
            print(f"OK   {file_path}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
