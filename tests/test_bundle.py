import unittest
from tools.build_release import ROOT, verify_bundle


class BundleConsistencyTests(unittest.TestCase):
    def test_prompt_bundle_matches_all_canonical_files(self):
        ok, rel = verify_bundle()
        self.assertTrue(ok, rel)

    def test_all_expected_phase_prompts_present(self):
        for name in [
            "00_PRODUCT_TRUTH",
            "01_UNIVERSAL_SYSTEM_XRAY",
            "02_DOMAIN_DEEP_AUDIT",
            "03_CROSS_SYSTEM_AUDIT",
            "04_ENGINEERING_BLUEPRINT",
            "05_CONTROLLED_IMPLEMENTATION",
            "06_SYSTEM_ACCEPTANCE_EVOLUTION",
        ]:
            self.assertTrue((ROOT / "phases" / (name + ".md")).is_file())


if __name__ == "__main__":
    unittest.main()
