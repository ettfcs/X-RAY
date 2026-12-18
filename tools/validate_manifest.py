#!/usr/bin/env python3
"""Validate v4 research manifest with the same mandatory jsonschema engine."""

import json
import sys
from pathlib import Path
from contract import schema_errors, verify_manifest


def main(path):
    try:
        val = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        print("ERROR: malformed manifest JSON:", e)
        return 1
    e = schema_errors(val, "investigation-manifest.schema.json")
    if not e:
        e += verify_manifest(None, val)
    if e:
        for x in e:
            print("ERROR:", x)
        return 2 if any("VALIDATION_UNAVAILABLE" in x for x in e) else 1
    print(
        "PASS: manifest schema, identifiers and dependency DAG (not evidence completeness)"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]) if len(sys.argv) == 2 else 2)
