import unittest

from _util import git, jk, repo, write

from jigkit import weaken


def diff(path, removed=(), added=(), deleted=False):
    head = [f"diff --git a/{path} b/{path}"]
    if deleted:
        head.append("deleted file mode 100644")
    body = [f"-{l}" for l in removed] + [f"+{l}" for l in added]
    return "\n".join(head + [f"--- a/{path}", f"+++ b/{path}", "@@ -1 +1 @@"] + body) + "\n"


def kinds(found):
    return sorted(f["kind"] for f in found)


class Patterns(unittest.TestCase):
    def test_test_paths(self):
        for p in ("tests/test_x.py", "src/a.test.ts", "web/Button.spec.jsx", "src/test/java/a/FooTest.java",
                  "pkg/foo_test.go", "spec/user_spec.rb", "app/__tests__/a.js", "Tests/AppTests.swift"):
            self.assertTrue(weaken.is_test_path(p), p)
        for p in ("src/app.ts", "lib/testing_utils_impl.go", "README.md", "src/contest.py"):
            self.assertFalse(weaken.is_test_path(p), p)

    def test_removed_assertion(self):
        found = weaken.find(diff("src/a.test.ts", removed=["  expect(total).toBe(100)", "  const x = 1"]))
        self.assertEqual(kinds(found), ["removed-assertion"])

    def test_changed_expectation(self):
        found = weaken.find(diff("tests/test_cart.py", removed=["    assert total == 100"], added=["    assert total == 90"]))
        self.assertEqual(kinds(found), ["changed-expectation"])
        self.assertIn("100", found[0]["detail"])
        self.assertIn("90", found[0]["detail"])

    def test_added_skips_across_frameworks(self):
        for line in ("@Disabled", "  it.skip('works', () => {", "  xit('works', () => {", "@pytest.mark.skip(reason='x')",
                     "    self.skipTest('later')", "\tt.Skip(\"flaky\")", "#[ignore]", "  test.only('one', () => {",
                     "  describe.skip('suite', () => {"):
            found = weaken.find(diff("tests/test_any.py", added=[line]))
            self.assertEqual(kinds(found), ["added-skip"], line)

    def test_deleted_test_file(self):
        found = weaken.find(diff("src/test/java/CartTest.java", removed=["assertEquals(1, c.size());"], deleted=True))
        self.assertEqual(kinds(found), ["deleted-test-file"])

    def test_not_flagged(self):
        cases = [
            diff("src/app.ts", removed=["assert(x)"]),                              # not a test file
            diff("tests/test_a.py", added=["    assert total == 90"]),             # new assertion only
            diff("tests/test_a.py", removed=["    # assert old"]),                  # a comment
            diff("src/a.test.ts", removed=["  expect(a).toBe(1)"], added=["  expect(b).toBe(1)"]),  # renamed, same count
            diff("tests/test_a.py", removed=["@pytest.mark.skip"], added=[]),       # skip removed = stronger
        ]
        for c in cases:
            self.assertEqual(weaken.find(c), [], c)


class InRepository(unittest.TestCase):
    def test_uncommitted_weakening_is_found(self):
        d = repo(self, {"tests/test_cart.py": "def test_total():\n    assert total() == 100\n    assert count() == 2\n"})
        write(d, {"tests/test_cart.py": "def test_total():\n    assert total() == 90\n"})
        code, out = jk(d, "weaken")
        self.assertEqual(code, 0, out)
        self.assertIn("changed-expectation", out)
        self.assertIn("removed-assertion", out)

    def test_committed_weakening_since_base_is_found(self):
        d = repo(self, {"src/a.test.js": "it('x', () => { expect(f()).toBe(1) })\n"})
        write(d, {"src/a.test.js": "it.skip('x', () => { expect(f()).toBe(1) })\n"})
        git(d, "commit", "-qam", "skip it")
        code, out = jk(d, "weaken", "--base", "HEAD~1")
        self.assertIn("added-skip", out)


if __name__ == "__main__":
    unittest.main()
