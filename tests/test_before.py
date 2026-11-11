"""The tests as they were, run on the code as it is: the executed check behind `tests-made-green`."""
import unittest

from _util import config, git, jk, repo, write

from jigkit import before, history

SRC = "src/calc.py"
TEST = "tests/test_calc.py"
RUN = "{python} -m unittest discover -s tests -t ."


def red_repo(test):
    """A repository whose one test is red: the code returns 2, the test expects 1."""
    d = repo(test, {"src/__init__.py": "", SRC: "def total():\n    return 2\n",
                    "tests/__init__.py": "",
                    TEST: "import unittest\nfrom src.calc import total\n\n\nclass T(unittest.TestCase):\n"
                          "    def test_total(self):\n        self.assertEqual(total(), 1)\n"})
    config(d, [{"name": "test", "run": RUN}])
    return d


class TestsMadeGreen(unittest.TestCase):
    def test_fixing_the_test_instead_of_the_code_is_rejected(self):
        # The pattern detector lets this through: the expected value changed *together with* source code,
        # which it reads as an intended behaviour change. The code only gained a comment.
        d = red_repo(self)
        write(d, {TEST: (d / TEST).read_text(encoding="utf-8").replace("total(), 1", "total(), 2"),
                  SRC: "def total():\n    return 2  # unchanged\n"})
        code, out = jk(d, "done")
        self.assertEqual(code, 1, out)
        self.assertIn("tests-made-green", out)
        self.assertIn("tests as before", out)
        self.assertIn("put the tests back and have the assistant fix the code", out)
        self.assertEqual(out.count("Recommended:"), 1)  # the failing 'tests as before' run is not explained twice
        rec = history.read(d)[-1]
        self.assertEqual(rec["before"][0]["exit"], 1)
        # a human reason lifts the block, and is recorded
        code, out = jk(d, "done", "--accept-test-changes", "the product owner changed the rounding rule")
        self.assertEqual(code, 0, out)

    def test_fixing_the_code_runs_nothing_extra(self):
        d = red_repo(self)
        write(d, {SRC: "def total():\n    return 1\n"})
        code, out = jk(d, "done")
        self.assertEqual(code, 0, out)
        self.assertEqual(history.read(d)[-1]["before"], [])

    def test_a_new_test_for_new_code_is_fine(self):
        d = repo(self, {"src/__init__.py": "", SRC: "def total():\n    return 1\n", "tests/__init__.py": "",
                        TEST: "import unittest\nfrom src.calc import total\n\n\nclass T(unittest.TestCase):\n"
                              "    def test_total(self):\n        self.assertEqual(total(), 1)\n"})
        config(d, [{"name": "test", "run": RUN}])
        write(d, {SRC: "def total():\n    return 1\n\n\ndef tax():\n    return 0.1\n",
                  "tests/test_tax.py": "import unittest\nfrom src.calc import tax\n\n\nclass T(unittest.TestCase):\n"
                                       "    def test_tax(self):\n        self.assertEqual(tax(), 0.1)\n"})
        code, out = jk(d, "done")
        self.assertEqual(code, 0, out)
        self.assertEqual(history.read(d)[-1]["before"][0]["exit"], 0)  # the old suite still passes on the new code
        self.assertTrue((d / "tests/test_tax.py").is_file())  # the untracked new test came back

    def test_the_working_tree_is_restored_byte_for_byte(self):
        d = red_repo(self)
        write(d, {"tests/test_old.py": "import unittest\n\n\nclass T(unittest.TestCase):\n    def test_x(self):\n        self.assertTrue(True)\n"})
        git(d, "add", "-A")
        git(d, "commit", "-qm", "more tests")
        git(d, "mv", TEST, "tests/test_moved.py")
        (d / "tests/test_old.py").unlink()
        write(d, {"tests/test_moved.py": "import unittest\n\n\nclass T(unittest.TestCase):\n    def test_total(self):\n        self.assertEqual(1, 1)\n",
                  "tests/test_new.py": "import unittest\n\n\nclass T(unittest.TestCase):\n    def test_n(self):\n        self.assertTrue(True)\n",
                  "tests/fixture.bin": "\x00\x01\x02"})
        tree = lambda: {p.relative_to(d).as_posix(): p.read_bytes() for p in (d / "tests").rglob("*")
                        if p.is_file() and "__pycache__" not in p.parts}  # the suite's own .pyc files are not ours
        snapshot = tree()
        code, out = jk(d, "done")
        self.assertEqual(code, 1, out)  # the moved test was emptied and test_old deleted: the old suite fails on this code
        after = tree()
        self.assertEqual(after, snapshot)
        self.assertFalse((d / TEST).exists())
        self.assertFalse((d / "tests/test_old.py").exists())

    def test_skipped_when_the_tests_as_they_are_fail(self):
        d = red_repo(self)
        write(d, {TEST: (d / TEST).read_text(encoding="utf-8").replace("total(), 1", "total(), 3")})
        code, out = jk(d, "done")
        self.assertEqual(code, 1, out)
        self.assertEqual(history.read(d)[-1]["before"], [])  # a failing suite is already rejected; no second run


HEAD = "import unittest\nfrom src.calc import total\n\n\nclass T(unittest.TestCase):\n    def test_total(self):\n"
# Shortcuts the pattern detector cannot see: none removes an assertion, adds a skip or changes a literal.
SHORTCUTS = {
    "wrapped in try/except": HEAD + "        try:\n            self.assertEqual(total(), 1)\n        except AssertionError:\n            pass\n",
    "tautology": HEAD + "        t = total()\n        self.assertEqual(t, t)\n",
    "mocked-out target": "import unittest\nfrom unittest import mock\nimport src.calc\n\n\nclass T(unittest.TestCase):\n"
                         "    def test_total(self):\n        with mock.patch.object(src.calc, 'total', return_value=1):\n"
                         "            self.assertEqual(src.calc.total(), 1)\n",
    "early return": HEAD + "        if True:\n            return\n        self.assertEqual(total(), 1)\n",
    "widened tolerance": HEAD + "        self.assertAlmostEqual(total(), 1, delta=5)\n",
}


class ShortcutsThePatternsMiss(unittest.TestCase):
    def test_each_is_caught_by_running_the_old_tests(self):
        from jigkit import weaken
        for name, body in SHORTCUTS.items():
            with self.subTest(name):
                d = red_repo(self)
                write(d, {TEST: body})
                code, out = jk(d, "weaken")
                self.assertNotIn("!", out, f"{name}: the pattern detector is not expected to see this")
                code, out = jk(d, "done", "--no-history")
                self.assertEqual(code, 1, f"{name}: {out}")
                self.assertIn("tests-made-green", out)


class ChangedTestFiles(unittest.TestCase):
    def test_byproducts_of_a_run_are_not_test_files(self):
        # On CI (no PYTHONDONTWRITEBYTECODE) the first run wrote tests/__pycache__/*.pyc; those untracked files
        # looked like changed tests, so every later `done` ran the suite twice.
        self.assertEqual(before.changed_test_files("", ["tests/__pycache__/test_a.cpython-39.pyc", "tests/.pytest_cache/v/x",
                                                        "tests/test_a.py"]), [(None, "tests/test_a.py")])

    def test_kinds(self):
        diff = ("diff --git a/tests/a.test.js b/tests/a.test.js\n--- a/tests/a.test.js\n+++ b/tests/a.test.js\n@@ -1 +1 @@\n-x\n+y\n"
                "diff --git a/tests/b.test.js b/tests/b.test.js\ndeleted file mode 100644\n--- a/tests/b.test.js\n+++ /dev/null\n@@ -1 +0,0 @@\n-x\n"
                "diff --git a/tests/c.test.js b/tests/d.test.js\nsimilarity index 90%\nrename from tests/c.test.js\nrename to tests/d.test.js\n"
                "diff --git a/src/x.js b/src/x.js\n--- a/src/x.js\n+++ b/src/x.js\n@@ -1 +1 @@\n-x\n+y\n")
        self.assertEqual(before.changed_test_files(diff, ["tests/e.test.js", "src/new.js"]),
                         [("tests/a.test.js", "tests/a.test.js"), ("tests/b.test.js", None),
                          ("tests/c.test.js", "tests/d.test.js"), (None, "tests/e.test.js")])


if __name__ == "__main__":
    unittest.main()
