"""Shared helpers for the measurement scripts. Reads files and git history only — never runs project code."""
import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lib"))

SKIP = {".git", "node_modules", ".venv", "venv", "build", "dist", "target", "out", ".next", ".gradle", "vendor",
        "__pycache__", ".idea", ".jigkit"}


def git(cwd, *args):
    return subprocess.run(["git", *args], cwd=str(cwd), capture_output=True, text=True, encoding="utf-8",
                          errors="replace").stdout


def find_repos(roots, max_depth=4):
    """Every git repository (folder with a .git dir or file) under the roots; does not descend into a found repo."""
    out = []
    for root in roots:
        root = Path(root)
        base = len(root.parts)
        for cur, dirs, files in os.walk(root):
            p = Path(cur)
            if (p / ".git").exists():
                out.append(p)
                dirs[:] = []
                continue
            if len(p.parts) - base >= max_depth:
                dirs[:] = []
                continue
            dirs[:] = [d for d in dirs if d not in SKIP and not d.startswith(".")]
    return sorted(set(out))
