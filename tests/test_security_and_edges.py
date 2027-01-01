"""Security and edge-case regression tests for app.js and index.html."""

import re
import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _extract_js_function(js_src: str, name: str) -> str:
    m = re.search(rf"function {name}\([^)]*\)\s*\{{[^}}]*\}}", js_src)
    assert m is not None, f"could not locate function {name} in app.js"
    return m.group(0)


class TestAppJsSecurity(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.js = (ROOT / "app.js").read_text(encoding="utf-8")
        cls.html = (ROOT / "index.html").read_text(encoding="utf-8")

    def test_csv_cell_neutralizes_formula_injection(self) -> None:
        node = shutil.which("node")
        if not node:
            self.skipTest("node not available")
        fn = _extract_js_function(self.js, "csvCell")
        check_js = "\n".join(
            [
                fn,
                "const assert = require('assert');",
                "assert.strictEqual(csvCell('=1+1'), \"'=1+1\");",
                "assert.strictEqual(csvCell('+cmd'), \"'+cmd\");",
                "assert.strictEqual(csvCell('-cmd'), \"'-cmd\");",
                "assert.strictEqual(csvCell('@SUM(1,2)'), '\"\\'@SUM(1,2)\"');",
                "assert.strictEqual(csvCell('\\tfoo'), \"'\\tfoo\");",
                "assert.strictEqual(csvCell('a\\rb'), '\"a\\rb\"');",
                "assert.strictEqual(csvCell('plain text'), 'plain text');",
                "assert.strictEqual(csvCell(null), '');",
            ]
        )
        res = subprocess.run(
            [node, "-e", check_js], capture_output=True, text=True, check=False
        )
        self.assertEqual(res.returncode, 0, res.stderr)

    def test_empty_series_and_zero_division_guards_present(self) -> None:
        self.assertIn("if (!pts.length) return;", self.js)
        self.assertIn("const completedPct = c.decided ?", self.js)
        self.assertIn("const bountyPct = modeTotal ?", self.js)

    def test_methods_copy_does_not_contradict_telemetry_scripts(self) -> None:
        self.assertNotIn("no analytics, no tracking", self.html.lower())
        self.assertIn("disable_session_recording:true", self.html)
        self.assertIn("autocapture:false", self.html)


if __name__ == "__main__":
    unittest.main()
