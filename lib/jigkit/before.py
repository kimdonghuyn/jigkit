"""Run the tests as they were *before* the change against the code as it is *now*.

A pattern can only recognise the shortcuts it has seen: a removed assert, a skip, a changed value. It
cannot see a mocked-out function, a tautology (`expect(t).toBe(t)`), a widened tolerance or an early
return — and it approves the most ordinary shortcut of all: edit the code a little, then "fix" the
expected value. Running the previous tests on the new code asks the question directly:

    did the suite go green because the code was fixed, or because the tests were changed?

If the tests as they were fail on the new code while the tests as they are pass, the test changes are
what made it green. That blocks until a human says why (an intended behaviour change is a fine
reason; it is still the human's to give).

Mechanics: only files on test paths are swapped — modified ones restored from the base commit, new
ones set aside, deleted and renamed ones put back — the configured test checks run once more, then
every file is put back byte for byte. Tests that live inside source files (Rust's `#[cfg(test)]`) are
not covered. Nothing runs when no test file changed, so an ordinary source change costs nothing.
"""
import os
import shutil
import subprocess
import tempfile
from contextlib import contextmanager
from pathlib import Path

from . import checks, verdict, weaken

KIND = "tests-made-green"
# Byproducts of running a suite, not tests: swapping them would trigger a second run on every change.
BYPRODUCT_DIRS = {"__pycache__", "node_modules", ".pytest_cache", ".mypy_cache", ".ruff_cache", "coverage", ".nyc_output"}
BYPRODUCT_SUFFIXES = {".pyc", ".pyo", ".log"}


def _byproduct(path):
    parts = path.replace("\\", "/").split("/")
    return bool(set(parts[:-1]) & BYPRODUCT_DIRS) or Path(parts[-1]).suffix in BYPRODUCT_SUFFIXES


def _show(root, base, path):
    """Bytes of `path` at `base`, or None when it did not exist there."""
    r = subprocess.run(["git", "show", f"{base}:{path}"], cwd=str(root), capture_output=True)
    return r.stdout if r.returncode == 0 else None


# mtime given to the swapped-in files. Caches keyed on mtime and size (.pyc) would otherwise serve the new
# content when the old one has the same size and was written in the same second — a time no real edit has.
BEFORE_STAMP = 946684800  # 2000-01-01T00:00:00Z


def changed_test_files(diff, untracked):
    """[(old path or None, new path or None)] for every test file the change touched.

    (p, p) modified · (None, p) new · (p, None) deleted · (old, new) renamed."""
    out = []
    for path, f in weaken.parse_diff(diff).items():
        old, new = f["from"], path
        if not (weaken.is_test_path(old) or weaken.is_test_path(new)) or _byproduct(new):
            continue
        if f["deleted"]:
            out.append((old, None))
        elif f["added_file"]:
            out.append((None, new))
        else:
            out.append((old, new))
    out += [(None, p) for p in untracked if weaken.is_test_path(p) and not _byproduct(p)]
    return out


@contextmanager
def swapped(root, base, files):
    """Put the test files as they were at `base` in place, yield, then restore the working tree exactly.

    Every touched file is first copied to a temporary folder; if restoring fails, that folder's
    location is reported so nothing is lost."""
    root = Path(root)
    paths = sorted({p for pair in files for p in pair if p})
    backup = Path(tempfile.mkdtemp(prefix="jigkit-tests-"))
    saved = {}
    for p in paths:
        target = root / p
        if target.is_file():
            (backup / p).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(target, backup / p)
            saved[p] = True
        else:
            saved[p] = False
    try:
        for old, new in files:
            if new and (root / new).is_file() and new != old:
                (root / new).unlink()
            if old:
                before = _show(root, base, old)
                if before is None:
                    continue
                (root / old).parent.mkdir(parents=True, exist_ok=True)
                (root / old).write_bytes(before)
                os.utime(root / old, (BEFORE_STAMP, BEFORE_STAMP))
        yield
    finally:
        try:
            for p, existed in saved.items():
                target = root / p
                if existed:
                    target.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(backup / p, target)
                elif target.is_file():
                    target.unlink()
        except OSError as e:
            raise RuntimeError(f"could not restore test files after the check: {e} — copies are in {backup}")
        shutil.rmtree(backup, ignore_errors=True)


def run(root, base, diff, untracked, cfg_checks, timeout, only=None):
    """(finding or None, results of the extra test run). Empty results mean nothing had to run."""
    files = changed_test_files(diff, untracked)
    tests = [c for c in cfg_checks if c["name"].split(":")[0] in verdict.TEST_NAMES and (not only or c["name"] in only)]
    if not base or not files or not tests:
        return None, []
    with swapped(root, base, files):
        results = checks.run_all(tests, root, timeout)
    for r in results:
        r["name"] = f"{r['name']} (tests as before)"
    failed = [r for r in results if r.get("ran") and (r.get("exit") != 0 or r.get("timed_out"))]
    if not failed:
        return None, results
    names = sorted({(o or n) for o, n in files})
    shown = ", ".join(names[:3]) + (f" and {len(names) - 3} more" if len(names) > 3 else "")
    finding = {"file": shown, "kind": KIND, "severity": "block",
               "detail": f"the tests as they were before this change fail on the new code "
                         f"({failed[0]['name']}); the change to {len(names)} test file(s) is what makes the suite pass"}
    return finding, results
