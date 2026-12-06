"""Run the configured checks and record what actually happened — the only thing allowed to approve."""
import os
import subprocess
import time
from pathlib import Path

from . import config

TAIL_LINES = 40  # enough to show a failing test and its assertion; the full log stays in the terminal


def run_one(check, root, timeout, extra_env=None):
    cwd = Path(root) / check.get("cwd", ".")
    command = config.resolve(check["run"], cwd)
    env = dict(os.environ, CI="1", **(extra_env or {}))  # Jest/Vitest and friends stop watching and exit when CI is set
    started = time.monotonic()
    result = {"name": check["name"], "run": check["run"], "cwd": check.get("cwd", "."), "ran": True}
    if not cwd.is_dir():
        return {**result, "ran": False, "exit": None, "seconds": 0.0, "tail": f"folder not found: {cwd}"}
    try:
        p = subprocess.run(command, shell=True, cwd=str(cwd), env=env, capture_output=True,
                           text=True, encoding="utf-8", errors="replace", timeout=timeout)
        output, code, timed_out = (p.stdout or "") + (p.stderr or ""), p.returncode, False
    except subprocess.TimeoutExpired as e:
        output = ((e.stdout or b"").decode("utf-8", "replace") if isinstance(e.stdout, bytes) else (e.stdout or ""))
        code, timed_out = None, True
    tail = "\n".join(output.rstrip().splitlines()[-TAIL_LINES:])
    return {**result, "exit": code, "timed_out": timed_out, "seconds": round(time.monotonic() - started, 2), "tail": tail}


def run_all(checks, root, timeout=config.DEFAULT_TIMEOUT, only=None, extra_env=None):
    selected = [c for c in checks if not only or c["name"] in only]
    return [run_one(c, root, c.get("timeout", timeout), extra_env) for c in selected]
