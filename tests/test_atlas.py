import tempfile
import unittest
from pathlib import Path
from tools.validate_atlas import validate


class AtlasTests(unittest.TestCase):
    def test_valid_local_editable_graph_and_links(self):
        with tempfile.TemporaryDirectory() as root:
            r = Path(root)
            (r / "index.html").write_text(
                '<html><a href="master-map.svg">map</a><a href="domains/domain.html">domain</a></html>'
            )
            (r / "master-map.svg").write_text(
                '<svg xmlns="http://www.w3.org/2000/svg"><text>Map</text></svg>'
            )
            (r / "master-map.mmd").write_text("graph TD\n A-->B\n")
            (r / "domains").mkdir()
            (r / "domains/domain.html").write_text("<html>detail</html>")
            errors, warnings = validate(r)
            self.assertEqual(errors, [])
            self.assertTrue(warnings)

    def test_missing_link_and_svg_failure(self):
        with tempfile.TemporaryDirectory() as root:
            r = Path(root)
            (r / "index.html").write_text('<a href="missing.svg">missing</a>')
            (r / "master-map.svg").write_text("<svg>broken")
            (r / "source.mmd").write_text("graph TD\n")
            errors, _ = validate(r)
            self.assertTrue(any("Broken local link" in x for x in errors))
            self.assertTrue(any("Invalid SVG XML" in x for x in errors))


if __name__ == "__main__":
    unittest.main()
