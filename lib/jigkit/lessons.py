"""A rejection that keeps coming back is a rule waiting to be written.

`done` already records every rejection in `.jigkit/history.jsonl`. This module reads those records,
groups the reasons, and lists the ones that repeated — candidates for a project rule or an earlier
check. Code builds the candidates (box ①); the person decides (box ④); the assistant only phrases
the rule in the person's words. Decisions live in `.jigkit/lessons.json` so a candidate is shown once.
"""
import json
import re
from collections import OrderedDict
from pathlib import Path

LESSONS_REL = Path(".jigkit") / "lessons.json"
DEFAULT_MIN = 2  # the same reason twice is a pattern, not an accident

_CHECK = re.compile(r"^(?P<name>[\w:.\-/ ]+?) (?P<how>failed \(exit -?\d+\)|timed out)$")


def keys_of(record):
    """Normalised reason keys of one rejected `done` record. Exit codes and file counts are dropped
    so the same cause lands on the same key."""
    if record.get("kind") != "done" or record.get("verdict") != "rejected":
        return []
    keys = []
    for reason in record.get("reasons") or []:
        m = _CHECK.match(reason)
        if m:
            keys.append(f"check:{m.group('name')}:{'timed-out' if m.group('how') == 'timed out' else 'failed'}")
        elif reason.startswith("the tests as they were fail"):
            keys.append("tests:made-green")
        elif reason.startswith("tests weakened"):
            kinds = sorted({w.get("kind", "?") for w in record.get("weakened") or [] if w.get("severity", "block") == "block"})
            keys += [f"tests:weakened:{k}" for k in kinds] or ["tests:weakened"]
    return list(OrderedDict.fromkeys(keys))


def suggestion(key):
    """What a person could turn this into. Plain words; the assistant translates and the person chooses."""
    if key.startswith("check:"):
        name = key.split(":")[1]
        if key.endswith(":timed-out"):
            return f"'{name}' keeps timing out: raise its timeout in .jigkit/config.json or split it into a quick part that runs every time and a slow part that runs before deploy"
        return f"'{name}' keeps failing when the work is called done: add a rule to the project's rules file that '{name}' is run before saying done, or move the part that fails into an earlier, smaller check"
    if key == "tests:made-green":
        return "the tests keep being changed to make the suite pass: add a rule that a failing test is reported, never edited, until the person decides"
    if key.startswith("tests:weakened"):
        kind = key.split(":")[-1] if key.count(":") == 2 else "any"
        return f"tests keep being weakened ({kind}): add a rule that no assertion is removed and no test is skipped without the person's reason"
    return "this reason repeats: write down what to do differently next time"


def read_decisions(root):
    p = Path(root) / LESSONS_REL
    if not p.exists():
        return []
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except ValueError:
        return []
    return data if isinstance(data, list) else []


def decide(root, key, outcome, text, ts):
    """Record the person's decision. outcome: promoted (became a rule) or dismissed (not a rule)."""
    if outcome not in ("promoted", "dismissed"):
        raise ValueError("outcome must be promoted or dismissed")
    decisions = [d for d in read_decisions(root) if d.get("key") != key]
    entry = {"key": key, "outcome": outcome, "text": text or "", "ts": ts}
    decisions.append(entry)
    p = Path(root) / LESSONS_REL
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(decisions, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return entry


def candidates(records, decisions=None, minimum=DEFAULT_MIN):
    """Reasons that rejected `done` at least `minimum` times and have no decision yet. Most frequent first."""
    decided = {d.get("key") for d in (decisions or [])}
    seen = OrderedDict()
    for r in records:
        for key in keys_of(r):
            s = seen.setdefault(key, {"key": key, "count": 0, "first": r.get("ts"), "last": r.get("ts")})
            s["count"] += 1
            s["last"] = r.get("ts")
    out = [dict(s, suggestion=suggestion(s["key"])) for s in seen.values() if s["count"] >= minimum and s["key"] not in decided]
    return sorted(out, key=lambda s: (-s["count"], s["key"]))


def lines(cands):
    if not cands:
        return ["no repeated rejection reasons — nothing to turn into a rule yet"]
    out = [f"{len(cands)} rejection reason(s) repeated — each is a candidate for a rule or an earlier check:"]
    for c in cands:
        out.append(f"  {c['key']}  ×{c['count']}  (first {str(c['first'])[:10]}, last {str(c['last'])[:10]})")
        out.append(f"    → {c['suggestion']}")
    out.append("decide with: jk lessons --decide <key> --as promoted|dismissed --text \"<the person's words>\"")
    return out
