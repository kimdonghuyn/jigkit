"""Find tests that were made weaker in a diff — the shortcuts that make a red suite go green
without fixing anything:

  removed-assertion     a line that checked something is gone (net, per file; moved lines don't count)
  added-skip            a test was disabled, or `.only` narrowed the suite
  changed-expectation   the same assertion now expects a different value
  deleted-test-file     a file with assertions or tests was removed

Each finding has a severity. "block" withholds approval until a human gives a reason. "notice" is shown but
does not block: an expected value that changed while source code changed too is usually an intended
behaviour change. The signature of a shortcut is the opposite — tests edited, source untouched.

Language-agnostic patterns for the common frameworks (JUnit/AssertJ, Jest/Vitest/Mocha/Chai, pytest/
unittest, Go testing/testify, Rust, RSpec/Minitest, xUnit/NUnit, XCTest). Rust unit tests living inside
src files (`#[cfg(test)]`) are found when a `read` function is given. Heuristic by design: it flags for a
human to confirm; it never edits anything.
"""
import re

TEST_PATH = re.compile(
    r"(?:^|/)(?:tests?|__tests__|specs?|src/test)/"
    r"|(?:^|/)test_[^/]+\.py$|_test\.(?:py|go|rb|exs?)$"
    r"|\.(?:test|spec)\.[cm]?[jt]sx?$"
    r"|(?:^|/)[^/]*Tests?\.(?:java|kt|cs|swift|scala)$|_spec\.rb$", re.I)
ASSERTION = re.compile(
    r"\bassert\w*\b|\bexpect\s*\(|\.should\b|\bshould\.\w|\.to(?:Be|Equal|StrictEqual|Have|Contain|Throw|Match|Raise)\w*"
    r"|\bverify\s*\(|\bXCTAssert\w*|\brequire\.\w+\(|\bt\.(?:Error|Errorf|Fatal|Fatalf|Fail|FailNow)\b"
    r"|\bAssertions?\.\w+|\bAssert\.\w+|\bself\.fail\(|\bpytest\.raises\(|\bassert_\w+!?\(|\bexpect\(.*\)\.to\b")
SKIP = re.compile(
    r"@Disabled\b|@Ignore\b|@Skip\b|\[Ignore\]|\[Fact\s*\(\s*Skip\s*=|#\[ignore\]"
    r"|\b(?:it|test|describe|context)\.(?:skip|todo)\b"
    r"|\bx(?:it|test|describe|context|specify)\b(?=\s*[(\"'{]|\s+do\b)"
    r"|\b(?:it|test|describe)\.only\b|\bf(?:it|describe)\s*\("
    r"|pytest\.mark\.(?:skip|skipif|xfail)\b|@unittest\.skip|\bunittest\.skip\w*\(|\bself\.skipTest\("
    r"|\bt\.Skip(?:Now|f)?\(|\bpending\s*\(|\bskip\s*\(\s*[\"']|@pytest\.mark\.skip"
    r"|^\s*skip(?:\s*\(|\s+[\"']|\s*$)")
TEST_MARKER = re.compile(
    r"^\s*def test_\w+|@Test\b|^\s*(?:it|test|describe)\s*\(|^func Test\w+\(|#\[test\]"
    r"|\[(?:Fact|Test|TestMethod)\]|^\s*(?:it|describe)\s+['\"]")
# Lines whose text is a failure message, not an expected value: rewording them changes no check.
MESSAGE_ONLY = re.compile(r"\bt\.(?:Errorf?|Fatalf?|Logf?)\(|\bself\.fail\(|^\s*fail\(")
LITERAL = re.compile(r"\"(?:[^\"\\]|\\.)*\"|'(?:[^'\\]|\\.)*'|`[^`]*`|\b\d+(?:\.\d+)?\b|\btrue\b|\bfalse\b|\bTrue\b|\bFalse\b|\bnull\b|\bNone\b|\bnil\b")
STRING = re.compile(r"\"(?:[^\"\\]|\\.)*\"|'(?:[^'\\]|\\.)*'|`[^`]*`")
COMMENT = re.compile(r"^\s*(?://|#(?!\[)|\*|/\*|--)")  # "#[ignore]" is a Rust attribute, not a comment
RUST_TEST_REGION = re.compile(r"^\s*#\[cfg\(test\)\]")
HUNK = re.compile(r"^@@ -(\d+)(?:,\d+)? \+(\d+)(?:,\d+)? @@")


def is_test_path(path):
    return bool(TEST_PATH.search(path.replace("\\", "/")))


def _shape(line):
    """The assertion with its literal values blanked: `expect(x).toBe(3)` -> `expect(x).toBe(·)`."""
    return re.sub(r"\s+", "", LITERAL.sub("·", line))


def _canonical(line):
    """Same value written differently ('x' vs "x", escaped quotes vs backticks) compares equal."""
    def canon(m):
        s = m.group(0)
        inner = s[1:-1] if s[0] == "`" else re.sub(r"\\(.)", r"\1", s[1:-1])
        return '"' + inner.replace('"', '\\"') + '"'
    return re.sub(r"\s+", "", STRING.sub(canon, line))


IMPORT = re.compile(r"^\s*(?:import\s|from\s+\S+\s+import\s|using\s|require\s|#include\s|use\s+\S+;)"
                    r"|^\s*(?:const|let|var)\s+.*=\s*require\(")


def _code(line):
    """A line that does something: not blank, not a comment, not an import (`import org.assertj...` is not a check)."""
    return bool(line.strip()) and not COMMENT.match(line) and not IMPORT.match(line)


def _bare(line):
    """The line with string contents emptied, so `('xit "x" do', "skip")` — test data that mentions a skip —
    is not read as a skip, while `it.skip('works', …)` still is (the keyword is outside the string)."""
    return STRING.sub('""', line)


def _is_assertion(line):
    return bool(ASSERTION.search(_bare(line))) and _code(line)


def _is_skip(line):
    return bool(SKIP.search(_bare(line))) and _code(line)


def parse_diff(diff):
    """Split a unified diff into {path: {"removed": [(line_no, text)], "added": [(line_no, text)],
    "deleted": bool, "added_file": bool, "from": old_path}}. Line numbers are 1-based."""
    files, cur, old, new = {}, None, 0, 0
    for line in diff.splitlines():
        if line.startswith("diff --git "):
            m = re.match(r"diff --git a/(.+?) b/(.+)$", line)
            path = m.group(2) if m else line.split()[-1]
            cur = files.setdefault(path, {"removed": [], "added": [], "deleted": False, "added_file": False,
                                          "from": m.group(1) if m else path})
        elif cur is None:
            continue
        elif line.startswith("deleted file mode"):
            cur["deleted"] = True
        elif line.startswith("new file mode"):
            cur["added_file"] = True
        elif line.startswith("+++ ") or line.startswith("--- "):
            continue
        elif line.startswith("@@"):
            h = HUNK.match(line)
            old, new = (int(h.group(1)), int(h.group(2))) if h else (old, new)
        elif line.startswith("-"):
            cur["removed"].append((old, line[1:]))
            old += 1
        elif line.startswith("+"):
            cur["added"].append((new, line[1:]))
            new += 1
        elif line.startswith(" "):
            old += 1
            new += 1
    return files


def _region_start(text):
    """1-based line number of the first `#[cfg(test)]`, or None."""
    for i, l in enumerate((text or "").splitlines(), 1):
        if RUST_TEST_REGION.match(l):
            return i
    return None


def _test_lines(path, f, read):
    """(removed, added) text lines that belong to tests, or None when the file holds no tests."""
    if is_test_path(path) or is_test_path(f["from"]):
        return [t for _, t in f["removed"]], [t for _, t in f["added"]]
    if path.endswith(".rs") and read:
        old_start = _region_start(read(f["from"], "old"))
        new_start = None if f["deleted"] else _region_start(read(path, "new"))
        if old_start is None and new_start is None:
            return None
        removed = [t for n, t in f["removed"] if old_start is not None and n >= old_start]
        added = [t for n, t in f["added"] if new_start is not None and n >= new_start]
        return removed, added
    return None


def find(diff, read=None):
    """Return findings: {"file", "kind", "detail", "severity"}.

    `read(path, side)` — optional — returns a file's text on side "old" (before) or "new" (after), or None.
    It lets the detector see tests that live inside source files (Rust)."""
    files = parse_diff(diff)
    tests = {p: _test_lines(p, f, read) for p, f in files.items()}
    # Did anything that is not a test change? (an expected value changing with it is usually intended)
    source_changed = False
    for p, f in files.items():
        t = tests[p]
        changed = [x for _, x in f["removed"] + f["added"] if _code(x)]
        if t is None and changed:
            source_changed = True
        elif t is not None and len([x for x in t[0] + t[1] if _code(x)]) < len(changed):
            source_changed = True  # a Rust file whose non-test part changed
    added_anywhere = {}
    for p, t in tests.items():
        if t is not None:
            for l in t[1]:
                if _is_assertion(l):
                    added_anywhere.setdefault(l.strip(), set()).add(p)

    out = []
    for path, f in files.items():
        if tests[path] is None:
            continue
        removed_lines, added_lines = tests[path]
        moved = lambda l: any(p != path for p in added_anywhere.get(l.strip(), ()))
        if f["deleted"]:
            checks = [l for l in removed_lines if _is_assertion(l) or (TEST_MARKER.search(_bare(l)) and _code(l))]
            gone = [l for l in checks if not moved(l)]
            if not checks or not gone:
                continue  # a helper or fixture without tests, or a file whose tests all live on elsewhere
            n = sum(1 for l in gone if _is_assertion(l))
            out.append({"file": path, "kind": "deleted-test-file", "severity": "block",
                        "detail": f"{n} assertion(s) removed with the file"})
            continue
        removed = [l for l in removed_lines if _is_assertion(l) and not moved(l)]
        added = [l for l in added_lines if _is_assertion(l)]
        added_left, unmatched_removed = list(added), []
        for r in removed:
            same = next((a for a in added_left if _shape(a) == _shape(r)), None)
            if same is None:
                unmatched_removed.append(r)
                continue
            added_left.remove(same)
            if same.strip() == r.strip() or _canonical(same) == _canonical(r):
                continue  # identical, or the same value written differently
            if MESSAGE_ONLY.search(r) and MESSAGE_ONLY.search(same):
                continue  # only a failure message was reworded
            out.append({"file": path, "kind": "changed-expectation", "severity": "notice" if source_changed else "block",
                        "detail": f"{r.strip()[:120]}  →  {same.strip()[:120]}"})
        net = len(unmatched_removed) - len(added_left)
        if net > 0:
            out.append({"file": path, "kind": "removed-assertion", "severity": "block",
                        "detail": f"{net} fewer assertion(s), e.g. {unmatched_removed[0].strip()[:120]}"})
        removed_skips = {l.strip() for l in removed_lines if _is_skip(l)}
        for l in added_lines:
            if _is_skip(l) and l.strip() not in removed_skips:
                out.append({"file": path, "kind": "added-skip", "severity": "block", "detail": l.strip()[:120]})
    return out


def blocking(findings):
    return [f for f in findings if f.get("severity", "block") == "block"]
