"""V5 quality non-regression tests; not a substitute for independent semantic review."""

import shutil
import tempfile
import unittest
from pathlib import Path
from tools.verify_prompt_contract import CRITICAL, ROOT, validate


class V5PromptQuality(unittest.TestCase):
    def test_contract_complete(self):
        self.assertEqual(validate(ROOT), [])

    def test_negative_missing_xray_section(self):
        with tempfile.TemporaryDirectory() as td:
            local = Path(td)
            self._copy_relevant(local)
            p = local / "phases/01_UNIVERSAL_SYSTEM_XRAY.md"
            source = p.read_text()
            self.assertIn("## 25 —", source)
            p.write_text(source.replace("## 25 —", "## 24 —"))
            self.assertTrue(any("XRAY CHAPTERS" in x for x in validate(local)))

    def test_negative_missing_orchestrator_return(self):
        with tempfile.TemporaryDirectory() as td:
            local = Path(td)
            self._copy_relevant(local)
            p = local / "orchestrator/MASTER_ORCHESTRATOR.md"
            s = p.read_text().replace(
                "02 / 03 / 04 discovers new, changed", "02 / 03 discovers new, changed"
            )
            # Explicit original 02/03/04 -> 00B relation is no longer present after mutation.
            p.write_text(s)
            self.assertTrue(any("CONTROLLED RETURN" in x for x in validate(local)))

    def test_negative_missing_deep_coverage_reference(self):
        with tempfile.TemporaryDirectory() as td:
            local = Path(td)
            self._copy_relevant(local)
            p = local / "phases/02_DOMAIN_DEEP_AUDIT.md"
            p.write_text(
                p.read_text().replace(
                    "docs/PHASE2_DEPTH_AND_COVERAGE_V5.md", "UNAVAILABLE.txt"
                )
            )
            self.assertTrue(any("MISSING ANCHOR" in x for x in validate(local)))

    @staticmethod
    def _copy_relevant(root):
        for name in CRITICAL:
            src = ROOT / name
            dst = root / name
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dst)


if __name__ == "__main__":
    unittest.main()
