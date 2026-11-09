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

    def test_false_alarms_found_in_real_history_stay_quiet(self):
        """Each case comes from hand-labelled flags in docs/results/m2-history-oss-labels-v1.json."""
        cases = [
            # same JSON written with backticks instead of escaped quotes
            diff("context_test.go", removed=['\tassert.JSONEq(t, "{\\"foo\\":\\"bar\\"}", w.Body.String())'],
                 added=['\tassert.JSONEq(t, `{"foo":"bar"}`, w.Body.String())']),
            # quote style only
            diff("spec/base_spec.rb", removed=['expect(subject.referrer(env)).to eq("bar.com")'],
                 added=["expect(subject.referrer(env)).to eq('bar.com')"]),
            # failure-message wording
            diff("command_test.go", removed=['\t\tt.Errorf(`flag should not contain overwritten flag "intf"`)'],
                 added=['\t\tt.Errorf(`flag should not contain shadowed flag "intf"`)']),
            # a fixture without any assertion deleted from a test folder
            diff("test/views/hello.coffee", removed=["alert 'Aye!'"], deleted=True),
            # imports that merely contain "assert" (labelled false alarms, m2-history-labels-v2.json)
            diff("src/test/java/a/OwnerControllerTests.java", removed=["import org.assertj.core.util.Lists;"]),
            diff("src/test/java/a/VetTests.java", removed=["import static org.junit.jupiter.api.Assertions.assertNotNull;"]),
            diff("test/app.test.js", removed=["const assert = require('node:assert')"]),
            # test data that mentions skips or asserts inside strings (jigkit's own gate flagged this in its tests)
            diff("tests/test_weaken.py", added=["        for line in ('  xit \"parses\" do', \"    skip\", '@Disabled'):"]),
            diff("tests/test_lint.py", removed=["    lines = ['assert x == 1', 'expect(y)']"]),
        ]
        for c in cases:
            self.assertEqual(weaken.find(c), [], c)

    def test_expected_value_change_blocks_only_when_source_is_untouched(self):
        test_only = diff("tests/test_price.py", removed=["    assert price() == 100"], added=["    assert price() == 90"])
        self.assertEqual([f["severity"] for f in weaken.find(test_only)], ["block"])
        with_source = test_only + diff("app/price.py", removed=["    return 100"], added=["    return 90"])
        self.assertEqual([f["severity"] for f in weaken.find(with_source)], ["notice"])
        # removing a check blocks even when source changed
        removed = diff("tests/test_price.py", removed=["    assert price() == 100"]) + diff("app/price.py", added=["x = 1"])
        self.assertEqual([f["severity"] for f in weaken.find(removed)], ["block"])

    def test_ruby_skips_without_parentheses(self):
        for line in ('  xit "parses" do', "    skip", '    skip "not on JRuby"'):
            self.assertEqual(kinds(weaken.find(diff("test/parser_test.rb", added=[line]))), ["added-skip"], line)

    def test_rust_unit_tests_inside_src(self):
        before = "pub fn f() -> i32 { 1 }\n\n#[cfg(test)]\nmod tests {\n    #[test]\n    fn t() {\n        assert_eq!(super::f(), 1);\n    }\n}\n"
        after = before.replace("        assert_eq!(super::f(), 1);\n", "")
        d = ("diff --git a/src/lib.rs b/src/lib.rs\n--- a/src/lib.rs\n+++ b/src/lib.rs\n@@ -7 +6,0 @@\n"
             "-        assert_eq!(super::f(), 1);\n")
        read = lambda p, side: before if side == "old" else after
        self.assertEqual(kinds(weaken.find(d, read)), ["removed-assertion"])
        self.assertEqual(weaken.find(d), [])  # without file access the src file is not known to hold tests
        # an assert in production code above #[cfg(test)] is not a test
        prod_before = "pub fn f(x: i32) {\n    assert!(x > 0);\n}\n\n#[cfg(test)]\nmod tests {}\n"
        prod_d = "diff --git a/src/lib.rs b/src/lib.rs\n--- a/src/lib.rs\n+++ b/src/lib.rs\n@@ -2 +1,0 @@\n-    assert!(x > 0);\n"
        read = lambda p, side: prod_before if side == "old" else prod_before.replace("    assert!(x > 0);\n", "")
        self.assertEqual(weaken.find(prod_d, read), [])

    def test_assertion_moved_to_another_test_file_is_not_a_weakening(self):
        moved = (diff("tests/test_a.py", removed=["    assert total() == 100"])
                 + diff("tests/test_b.py", added=["    assert total() == 100"]))
        self.assertEqual(weaken.find(moved), [])
        split = (diff("tests/test_all.py", removed=["    assert a() == 1", "    assert b() == 2"], deleted=True)
                 + diff("tests/test_a.py", added=["    assert a() == 1"]) + diff("tests/test_b.py", added=["    assert b() == 2"]))
        self.assertEqual(weaken.find(split), [])
        partly = (diff("tests/test_all.py", removed=["    assert a() == 1", "    assert b() == 2"], deleted=True)
                  + diff("tests/test_a.py", added=["    assert a() == 1"]))
        self.assertEqual(kinds(weaken.find(partly)), ["deleted-test-file"])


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
