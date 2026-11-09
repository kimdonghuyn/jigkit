"""`.jigkit/history.jsonl` — one JSON object per line, appended, never rewritten.

Committed with `merge=union` (set by setup in .gitattributes) so branches never conflict on it.
"""
import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from .config import HISTORY_REL


def append(root, entry):
    p = Path(root) / HISTORY_REL
    p.parent.mkdir(parents=True, exist_ok=True)
    record = {"ts": datetime.now(timezone.utc).isoformat(timespec="seconds"), **entry}
    with p.open("a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")
    return record


def read(root):
    p = Path(root) / HISTORY_REL
    if not p.exists():
        return []
    out = []
    for line in p.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line:
            try:
                out.append(json.loads(line))
            except ValueError:
                continue  # a hand-edited or half-written line must not break the whole history
    return out


def stats(records):
    done = [r for r in records if r.get("kind") == "done"]
    overhead = sorted(r["overhead_seconds"] for r in done if isinstance(r.get("overhead_seconds"), (int, float)))
    return {
        "runs": len(done),
        "verdicts": dict(Counter(r.get("verdict") for r in done)),
        "claimed_done_but_not_approved": sum(1 for r in done if r.get("claimed_done") and r.get("verdict") != "approved"),
        "approved_without_tests": sum(1 for r in done if r.get("verdict") == "approved" and r.get("tested") is False),
        "weakened_runs": sum(1 for r in done if any(w.get("severity", "block") == "block" for w in r.get("weakened") or [])),
        "fixes": sum(1 for r in records if r.get("kind") == "fix"),
        "causes": dict(Counter(r.get("cause") for r in records if r.get("kind") == "fix" and r.get("cause"))),
        "overhead_median": overhead[len(overhead) // 2] if overhead else None,
        "overhead_max": overhead[-1] if overhead else None,
    }
