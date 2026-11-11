"""`screen`: measurements become findings with a severity and plain words; the browser is the project's own."""
import json
import os
import unittest
from pathlib import Path

from _util import jk, repo, tempdir, write

from jigkit import screen


def measure(**over):
    base = {"url": "http://127.0.0.1:1/", "width": 1440, "shot": "x.png", "ok": True, "headlines": [], "overflow": 0,
            "contrast": [], "small": 0, "smallExamples": [], "tap": [], "broken": [], "margins": None, "gaps": [],
            "emoji": [], "gradient": 0, "shadow": 0, "reducedHidden": []}
    base.update(over)
    return base


class Findings(unittest.TestCase):
    def test_a_clean_page_has_none(self):
        self.assertEqual(screen.findings_from([measure()]), [])

    def test_each_measurement_becomes_a_finding_with_its_severity(self):
        m = measure(width=390, headlines=[{"text": "A very long title", "lines": 3}], overflow=24,
                    contrast=[{"text": "grey on grey", "ratio": 2.1, "need": 4.5}], small=5, smallExamples=["tiny"],
                    tap=[{"text": "Buy", "h": 28, "w": 60}], broken=["/missing.png"], margins={"left": 16, "right": 70},
                    gaps=[{"at": 2000, "height": 700}], reducedHidden=["Welcome"], emoji=["🚀 Launch"], gradient=1, shadow=3)
        f = screen.findings_from([m])
        by = {x["id"]: x for x in f}
        for fid in ("headline-lines", "overflow", "contrast", "small-text", "tap-target", "broken-image", "reduced-motion"):
            self.assertEqual(by[fid]["severity"], "block", fid)
        for fid in ("margins", "blank-gap", "emoji", "gradient", "shadow"):
            self.assertEqual(by[fid]["severity"], "warn", fid)
        self.assertIn("@390", by["overflow"]["where"])
        self.assertIn("3 lines", by["headline-lines"]["detail"])
        for fid in by:
            self.assertIn(fid, screen.EXPLAIN, f"{fid} needs a why and a fix in plain words")

    def test_a_little_small_text_only_warns_and_small_margin_drift_is_ignored(self):
        f = screen.findings_from([measure(small=2, smallExamples=["©"], margins={"left": 40, "right": 50})])
        self.assertEqual([(x["id"], x["severity"]) for x in f], [("small-text", "warn")])

    def test_a_page_that_could_not_be_measured_blocks(self):
        f = screen.findings_from([measure(ok=False, error="net::ERR_CONNECTION_REFUSED")])
        self.assertEqual(f[0]["id"], "unreachable")
        self.assertEqual(f[0]["severity"], "block")


class Probe(unittest.TestCase):
    def test_the_probe_is_valid_javascript_and_needs_only_playwright(self):
        import shutil
        import subprocess
        node = shutil.which("node")
        if not node:
            self.skipTest("node not on this machine")
        d = tempdir(self)
        (d / "probe.js").write_text(screen.PROBE, encoding="utf-8")
        r = subprocess.run([node, "--check", str(d / "probe.js")], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertNotIn("require('", screen.PROBE.replace("require(process.argv[2])", "").replace("require('fs')", "").replace("require('path')", ""))

    def test_without_playwright_the_command_says_how_to_get_it(self):
        d = repo(self)
        write(d, {".jigkit/config.json": json.dumps({"checks": [], "stacks": ["node", "nextjs"]})})
        code, out = jk(d, "screen", "--url", "http://127.0.0.1:9", "--no-history")
        self.assertEqual(code, 3, out)
        self.assertIn("playwright", out.lower())


@unittest.skipUnless(os.environ.get("JIGKIT_SCREEN_PROJECT"), "set JIGKIT_SCREEN_PROJECT to a built jigkit project with Playwright")
class RealBrowser(unittest.TestCase):
    def test_measures_the_project_at_three_widths(self):
        root = Path(os.environ["JIGKIT_SCREEN_PROJECT"])
        code, out = jk(root, "screen", "--no-history")
        self.assertIn(code, (0, 1), out)
        self.assertIn("1440", out)
        self.assertTrue(list((root / ".jigkit" / "screens").glob("*-390.png")))


if __name__ == "__main__":
    unittest.main()
