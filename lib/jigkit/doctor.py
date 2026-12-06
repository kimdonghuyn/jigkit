"""Check that this machine and this repository are ready for jigkit."""
import base64
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

from datetime import datetime, timedelta, timezone

from . import config, gitutil, lessons
from .history import read as read_history, stats as history_stats

PLUGIN_JSON = Path(__file__).resolve().parents[2] / ".claude-plugin" / "plugin.json"
REPO = "kimdonghuyn/jigkit"
NODE_MIN = 20  # Next.js 16 needs Node 20.9+

# How to get each tool, per operating system, for someone who has never installed one. The assistant
# shows the line; it runs nothing without the person's go-ahead.
INSTALL = {
    "git": {"darwin": "run: xcode-select --install  (installs git; macOS asks to confirm)",
            "win32": "run: winget install --id Git.Git -e  — or download from https://git-scm.com",
            "linux": "run: sudo apt install git  (Debian/Ubuntu) or your distribution's package manager"},
    "python": {"darwin": "macOS already has python3 — if this line shows, run: xcode-select --install",
               "win32": "run: winget install --id Python.Python.3.12 -e  — or download from https://python.org and tick \"Add python.exe to PATH\"",
               "linux": "run: sudo apt install python3  (Debian/Ubuntu)"},
    "node": {"darwin": "download the LTS installer from https://nodejs.org  (or: brew install node)",
             "win32": "run: winget install --id OpenJS.NodeJS.LTS -e  — or download the LTS installer from https://nodejs.org",
             "linux": "download from https://nodejs.org, or: sudo apt install nodejs npm"},
}


def install_hint(tool, platform=None):
    platform = platform or sys.platform
    key = "darwin" if platform == "darwin" else "win32" if platform.startswith("win") else "linux"
    return INSTALL[tool][key]


def _run(*cmd, timeout=15):
    try:
        p = subprocess.run(list(cmd), capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout)
        return p.returncode, (p.stdout + p.stderr).strip()
    except (OSError, subprocess.TimeoutExpired) as e:
        return None, str(e)


def installed_version():
    try:
        return json.loads(PLUGIN_JSON.read_text(encoding="utf-8"))["version"]
    except (OSError, ValueError, KeyError):
        return None


def latest_version():
    if not shutil.which("gh"):
        return None
    code, out = _run("gh", "api", f"repos/{REPO}/contents/.claude-plugin/plugin.json", "--jq", ".content")
    if code != 0:
        return None
    try:
        return json.loads(base64.b64decode(out).decode("utf-8"))["version"]
    except (ValueError, KeyError):
        return None


def week(records, now=None):
    """Records from the last seven days — enough to see a trend, short enough to notice a change (a new model, a new rule)."""
    now = now or datetime.now(timezone.utc)
    since = (now - timedelta(days=7)).isoformat()
    return [r for r in records if str(r.get("ts", "")) >= since]


def _vtuple(v):
    return tuple(int(x) for x in v.split(".")) if v else ()


def run(cwd="."):
    items = []

    def add(name, status, detail, fix=""):
        items.append({"name": name, "status": status, "detail": detail, "fix": fix})

    v = sys.version_info
    add("python", "ok" if v >= (3, 9) else "fail", f"{v.major}.{v.minor}.{v.micro}",
        "" if v >= (3, 9) else f"Python 3.9 or newer is needed — {install_hint('python')}")
    code, out = _run("git", "--version") if shutil.which("git") else (None, "not found")
    add("git", "ok" if code == 0 else "fail", out.replace("git version ", ""), "" if code == 0 else install_hint("git"))
    node = shutil.which("node")
    code, out = _run(node, "--version") if node else (None, "not found")
    major = int(m.group(1)) if code == 0 and (m := re.match(r"v?(\d+)", out)) else None
    if major is None:
        add("node", "warn", "not found", f"needed for web projects (Next.js) — {install_hint('node')}")
    elif major < NODE_MIN:
        add("node", "warn", out, f"Next.js needs Node {NODE_MIN} or newer — {install_hint('node')}")
    elif major % 2 == 1:
        add("node", "warn", out, f"{out} is not an LTS release (odd number); packages break in small ways on it — "
                                 f"install the LTS (22 or 24): {install_hint('node')}")
    else:
        add("node", "ok", out)
    if shutil.which("gh"):
        code, _ = _run("gh", "auth", "status")
        add("gh", "ok" if code == 0 else "warn", "logged in" if code == 0 else "not logged in",
            "" if code == 0 else "run: gh auth login  (needed for update checks and pull requests)")
    else:
        add("gh", "warn", "not found", "optional: install GitHub CLI for update checks and pull requests")
    add("claude", "ok" if shutil.which("claude") else "warn", "found" if shutil.which("claude") else "not on PATH",
        "" if shutil.which("claude") else "install Claude Code: https://code.claude.com")
    mine, latest = installed_version(), latest_version()
    if mine and latest and _vtuple(latest) > _vtuple(mine):
        add("jigkit", "warn", f"{mine} installed, {latest} available", "run: /plugin marketplace update jigkit, then restart")
    else:
        add("jigkit", "ok" if mine else "warn", f"{mine or '?'}" + ("" if latest else " (latest unknown)"))
    root = gitutil.repo_root(cwd)
    if not root:
        add("project", "warn", "not inside a git repository", "open a project folder")
    else:
        cfg = None
        try:
            cfg = config.load(root)
        except ValueError as e:
            add("project", "fail", str(e), "fix .jigkit/config.json or run /jigkit setup again")
        if cfg is not None:
            records = read_history(root)
            add("project", "ok", f"{len(cfg['checks'])} check(s) configured, {len(records)} history record(s)")
            recent = week(records)
            if recent:
                s = history_stats(recent)
                v = s["verdicts"]
                pending = lessons.candidates(records, lessons.read_decisions(root))
                detail = (f"last 7 days: done ×{s['runs']} — approved {v.get('approved', 0)}, rejected {v.get('rejected', 0)}, "
                          f"unverified {v.get('unverified', 0)}; said finished but not approved {s['claimed_done_but_not_approved']}; "
                          f"fixes {s['fixes']}; rules waiting for a decision {len(pending)}")
                add("history", "warn" if pending else "ok", detail,
                    "run: jk lessons — a rejection reason repeated; decide whether it becomes a rule" if pending else "")
        elif not any(i["name"] == "project" for i in items):
            add("project", "warn", "no .jigkit/config.json", "run: /jigkit setup")
    return items
