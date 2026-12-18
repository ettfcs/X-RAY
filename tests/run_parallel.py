#!/usr/bin/env python3
"""Run independent unittest methods in parallel for the framework's isolated temporary repos."""

import concurrent.futures
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def _ids(suite):
    for item in suite:
        if isinstance(item, unittest.TestSuite):
            yield from _ids(item)
        else:
            yield item.id()


# Discover every test so the parallel runner never drifts from the suite.
items = sorted(
    _ids(
        unittest.defaultTestLoader.discover(
            str(ROOT / "tests"), top_level_dir=str(ROOT)
        )
    )
)


def run(name):
    p = subprocess.run(
        [sys.executable, "-m", "unittest", name],
        cwd=ROOT,
        text=True,
        capture_output=True,
        timeout=90,
    )
    return (name, p.returncode, p.stdout + p.stderr)


with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
    results = list(pool.map(run, items))
fail = [x for x in results if x[1]]
for name, rc, out in results:
    print(("PASS" if rc == 0 else "FAIL"), name)
    if rc:
        print(out[-3000:])
print(f"TOTAL {len(items)} PASS {len(items)-len(fail)} FAIL {len(fail)}")
raise SystemExit(1 if fail else 0)
