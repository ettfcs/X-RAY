#!/usr/bin/env python3
"""Validate v4 ledger JSON and ID references. Requires jsonschema."""

import json
import sys
from pathlib import Path
from contract import schema_errors, verify_ledger


def main(path):
    try:
        val = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        print("ERROR: malformed ledger JSON:", e)
        return 1
    e = schema_errors(val, "project-ledger.schema.json")
    if not e:
        e += verify_ledger(val)
    if e:
        for x in e:
            print("ERROR:", x)
        return 2 if any("VALIDATION_UNAVAILABLE" in x for x in e) else 1
    print(
        "PASS: ledger schema, references, dependency DAGs, supersession and gate transitions (not content correctness)"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]) if len(sys.argv) == 2 else 2)
