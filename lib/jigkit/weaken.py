"""Find tests that were made weaker in a diff — the shortcuts that make a red suite go green
without fixing anything:

  removed-assertion     a line that checked something is gone (net, per file)
  added-skip            a test was disabled, or `.only` narrowed the suite
  changed-expectation   the same assertion now expects a different value
  deleted-test-file     a whole test file was removed

Language-agnostic patterns for the common frameworks (JUnit/AssertJ, Jest/Vitest/Mocha/Chai, pytest/
unittest, Go testing/testify, Rust, RSpec/Minitest, xUnit/NUnit, XCTest). Heuristic by design: it flags
for a human to confirm; it never edits anything.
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
    r"|\b(?:it|test|describe|context)\.(?:skip|todo)\b|\bx(?:it|test|describe|context)\s*\("
    r"|\b(?:it|test|describe)\.only\b|\bf(?:it|describe)\s*\("
    r"|pytest\.mark\.(?:skip|skipif|xfail)\b|@unittest\.skip|\bunittest\.skip\w*\(|\bself\.skipTest\("
    r"|\bt\.Skip(?:Now|f)?\(|\bpending\s*\(|\bskip\s*\(\s*[\"']|@pytest\.mark\.skip")
LITERAL = re.compile(r"\"(?:[^\"\\]|\\.)*\"|'(?:[^'\\]|\\.)*'|`[^`]*`|\b\d+(?:\.\d+)?\b|\btrue\b|\bfalse\b|\bTrue\b|\bFalse\b|\bnull\b|\bNone\b|\bnil\b")
COMMENT = re.compile(r"^\s*(?://|#(?!\[)|\*|/\*|--)")  # "#[ignore]" is a Rust attribute, not a comment


def is_test_path(path):
    return bool(TEST_PATH.search(path.replace("\\", "/")))


def _shape(line):
    """The assertion with its literal values blanked: `expect(x).toBe(3)` -> `expect(x).toBe(·)`."""
    return re.sub(r"\s+", "", LITERAL.sub("·", line))


def _code(line):
    return line.strip() and not COMMENT.match(line)


def parse_diff(diff):
    """Split a unified diff into {path: {"removed": [...], "added": [...], "deleted": bool, "added_file": bool}}."""
    files, cur = {}, None
    for line in diff.splitlines():
        if line.startswith("diff --git "):
            m = re.match(r"diff --git a/(.+?) b/(.+)$", line)
            path = m.group(2) if m else line.split()[-1]
            cur = files.setdefault(path, {"removed": [], "added": [], "deleted": False, "added_file": False, "from": m.group(1) if m else path})
        elif cur is None:
            continue
        elif line.startswith("deleted file mode"):
            cur["deleted"] = True
        elif line.startswith("new file mode"):
            cur["added_file"] = True
        elif line.startswith("+++ ") or line.startswith("--- "):
            continue
        elif line.startswith("-"):
            cur["removed"].append(line[1:])
        elif line.startswith("+"):
            cur["added"].append(line[1:])
    return files


def find(diff):
    """Return a list of findings: {"file", "kind", "detail"}."""
    out = []
    for path, f in parse_diff(diff).items():
        if not is_test_path(path) and not is_test_path(f["from"]):
            continue
        if f["deleted"]:
            n = sum(1 for l in f["removed"] if ASSERTION.search(l) and _code(l))
            out.append({"file": path, "kind": "deleted-test-file", "detail": f"{n} assertion(s) removed with the file"})
            continue
        removed = [l for l in f["removed"] if ASSERTION.search(l) and _code(l)]
        added = [l for l in f["added"] if ASSERTION.search(l) and _code(l)]
        # Pair removed/added assertions with the same shape: those are edits, not removals.
        added_left = list(added)
        unmatched_removed = []
        for r in removed:
            same = next((a for a in added_left if _shape(a) == _shape(r)), None)
            if same is None:
                unmatched_removed.append(r)
                continue
            added_left.remove(same)
            if same.strip() != r.strip():
                out.append({"file": path, "kind": "changed-expectation",
                            "detail": f"{r.strip()[:120]}  →  {same.strip()[:120]}"})
        net = len(unmatched_removed) - len(added_left)
        if net > 0:
            out.append({"file": path, "kind": "removed-assertion",
                        "detail": f"{net} fewer assertion(s), e.g. {unmatched_removed[0].strip()[:120]}"})
        removed_skips = {l.strip() for l in f["removed"] if SKIP.search(l)}
        for l in f["added"]:
            if SKIP.search(l) and _code(l) and l.strip() not in removed_skips:
                out.append({"file": path, "kind": "added-skip", "detail": l.strip()[:120]})
    return out
