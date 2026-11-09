"""Shared test helpers. Standard library only."""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LIB = ROOT / "lib"
if str(LIB) not in sys.path:
    sys.path.insert(0, str(LIB))

PY_OK = '{python} -c "import sys; sys.exit(0)"'
PY_FAIL = '{python} -c "import sys; print(\'boom\'); sys.exit(1)"'


def tempdir(test):
    d = tempfile.TemporaryDirectory()
    test.addCleanup(d.cleanup)
    return Path(d.name)


def write(root, files):
    for rel, text in files.items():
        p = Path(root) / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")


def git(cwd, *args):
    r = subprocess.run(["git", *args], cwd=str(cwd), capture_output=True, text=True, encoding="utf-8")
    if r.returncode != 0:
        raise AssertionError(f"git {' '.join(args)}: {r.stderr}")
    return r.stdout


def repo(test, files=None):
    """A fresh git repository with one commit."""
    d = tempdir(test)
    git(d, "init", "-q", "-b", "main")
    git(d, "config", "user.email", "t@example.com")
    git(d, "config", "user.name", "t")
    git(d, "config", "core.autocrlf", "false")
    write(d, files or {"README.md": "x\n"})
    git(d, "add", "-A")
    git(d, "commit", "-qm", "init")
    return d


def jk(root, *args):
    """Run the CLI as the skills do. Returns (exit code, stdout+stderr)."""
    r = subprocess.run([sys.executable, str(LIB / "jk.py"), "--root", str(root), *args], capture_output=True,
                       text=True, encoding="utf-8")
    return r.returncode, r.stdout + r.stderr


def config(root, checks):
    write(root, {".jigkit/config.json": json.dumps({"version": 1, "checks": checks})})
