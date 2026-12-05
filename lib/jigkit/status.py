"""Where this project stands and the one thing to do next.

A person who is not a developer should not have to know six commands. `status` reads what is on disk
and in the history — nothing runs — and names the next step with the command that does it. The
order is the path a project walks: set up → journey → references → done → launch → live.

Before the next step, the whole path (`stage_map`): every stage in order, which are behind, which one
the person is standing on. Someone led one step at a time without the map does not know how far it is.
"""
from datetime import datetime, timezone
from pathlib import Path

from . import config, detect, gitutil, history, journey, plan, refs, verdict

NOT_BUILT = "not built yet"


def _ago(ts):
    try:
        then = datetime.fromisoformat(ts)
    except (TypeError, ValueError):
        return "?"
    seconds = max(int((datetime.now(timezone.utc) - then).total_seconds()), 0)
    for unit, size in (("d", 86400), ("h", 3600), ("min", 60)):
        if seconds >= size:
            return f"{seconds // size}{unit} ago"
    return "just now"


def facts(root):
    """Everything `next` decides on, as plain data (also the --json output)."""
    root = Path(root)
    out = {"root": root.name, "head": gitutil.head(root), "config": None, "web": False, "journeys": [],
           "references": None, "changes": 0, "change": None, "last_done": None, "last_launch": None, "last_deploy": None, "plan": None}
    product = plan.load(root)
    if product is not None:
        missing = plan.problems(product)
        env = plan.derive(product["answers"]) if not missing else []
        out["plan"] = {"name": product["name"], "missing": len(missing), **(plan.summary(env) if env else {})}
    try:
        out["config"] = config.load(root)
    except ValueError as e:
        out["config_error"] = str(e)
    cfg = out["config"] or {}
    stacks = cfg.get("stacks") or detect.detect(root)["stacks"]
    out["web"] = "nextjs" in stacks or bool(cfg.get("launch"))  # journeys and launch are for things with screens
    base = gitutil.comparison_base(root, None)
    diff, untracked = gitutil.change_diff(root, base, exclude=(".jigkit",))
    out["changes"] = len(gitutil.changed_paths(diff, untracked))
    out["change"] = gitutil.change_id(root, base)
    out["journeys"] = [j["id"] for j in journey.load(root)]
    if out["journeys"]:
        _, _, problems, missing = refs.collect(root)
        out["references"] = {"problems": len(problems), "missing": len(missing)}
    for r in history.read(root):
        if r.get("kind") in ("done", "launch", "deploy"):
            out[f"last_{r['kind']}"] = {"verdict": r.get("verdict"), "ts": r.get("ts"), "head": r.get("head"),
                                        "change": r.get("change"), "trigger": r.get("trigger"), "url": r.get("url")}
    return out


def done_is_current(f):
    """The last approval covers exactly the change that is here now (committed since or not)."""
    done = f["last_done"]
    return bool(done and done["verdict"] == verdict.APPROVED and done.get("change") == f["change"])


def next_step(f):
    """(step id, what to do in plain words, command or None)."""
    if f.get("config_error"):
        return "setup", "the jigkit config is broken — set the project up again", "/jigkit:setup"
    if f["plan"] and f["plan"]["missing"]:
        return "plan", "finish the start interview — some answers are missing", "/jigkit:plan"
    if not f["config"] and f["plan"] is None and not f["head"]:
        return "plan", "say what you want to make — the start interview picks the environment for you", "/jigkit:plan"
    if not f["config"] and f["plan"] and not f["head"]:
        if f["plan"].get("ready"):
            return "new", "create the project from the plan — generator, tests, journeys, first commit, first approval", "/jigkit:new"
        return "new", ("the plan's app has no verified recipe yet (guided) — the assistant can set it up by hand, "
                       "unverified, then run /jigkit:setup"), None
    if not f["config"] and f["plan"] and not f["head"]:
        return "new", ("create the project from the plan (project creation is " + NOT_BUILT +
                       " — until then the assistant creates it from the recipe, then runs /jigkit:setup)"), None
    if not f["config"]:
        return "setup", "tell jigkit how this project is tested and built", "/jigkit:setup"
    if f["web"] and not f["journeys"]:
        return "design", "describe the first journey a visitor walks (the start interview is " + NOT_BUILT + ")", "/jigkit:design"
    if f["web"] and f["references"] and (f["references"]["problems"] or f["references"]["missing"]):
        return "design", "pick a real reference screen for every journey step", "/jigkit:design"
    if f["changes"] and not done_is_current(f):
        return "done", "the current change is not approved yet — run the checks", "/jigkit:done"
    if not f["web"]:
        return "live", "ready from jigkit's side — this is not a web project, so there is no launch check; commit and share it", None
    launch = f["last_launch"]
    if not launch:
        return "launch", "check what people and search engines will see before going live", "/jigkit:launch"
    if launch["verdict"] != verdict.APPROVED:
        return "launch", "the last launch check found missing pieces — fix them and run it again", "/jigkit:launch"
    dep = f["last_deploy"]
    if not dep:
        return "deploy", "put it online — jigkit checks it is ready and walks you through the host", "/jigkit:deploy"
    if dep["verdict"] != verdict.APPROVED:
        return "deploy", f"the live address was checked and something is missing ({dep['verdict']}) — fix it and check again", "/jigkit:deploy"
    return "live", f"online at {dep['url']} — check it again after each deploy with /jigkit:deploy --url, and bring requests to /jigkit:fix", None


# The path, in words for someone who has never built or launched anything: (id, title, what it is).
# No tool names and no developer words here — a test holds that line.
STAGES = [
    ("idea", "Decide what to make", "who it is for and what it does; the tools are picked from your answers"),
    ("build", "Create the starting point", "a site that opens on your computer, with automatic checks attached"),
    ("paths", "Decide the paths a visitor walks", "the screens someone goes through, in order: look, pay, finished"),
    ("look", "Choose how the screens look", "you pick real sites you like; nothing is designed without your choice"),
    ("launch", "Check before going live", "what search engines and shared links will show, plus privacy and terms pages"),
    ("online", "Put it online", "an address anyone can open; you press the button, it is checked before and after"),
    ("run", "Keep it running", "requests and errors get fixed, checked and written down"),
]
NO_SCREENS = ("idea", "build", "run")  # a library or a tool: nothing to look at, nothing to put on an address


def stage_map(f):
    """Every stage of the path: [{"n", "id", "title", "about", "state": done|here|todo, "note"}].
    Exactly one stage is `here`: the first one not finished. The last one, running, is never finished."""
    plan_ok = bool(f["plan"]) and not f["plan"]["missing"]
    built = bool(f["config"]) and not f.get("config_error")
    refs_ok = bool(f["journeys"]) and not ((f["references"] or {}).get("problems") or (f["references"] or {}).get("missing"))
    launch, dep = f["last_launch"], f["last_deploy"]
    finished = {
        "idea": (plan_ok or built) and not (f["plan"] and f["plan"]["missing"]),
        "build": built,
        "paths": bool(f["journeys"]),
        "look": refs_ok,
        "launch": bool(launch and launch["verdict"] == verdict.APPROVED),
        "online": bool(dep and dep["verdict"] == verdict.APPROVED),
        "run": False,
    }
    notes = {
        "idea": (f["plan"] or {}).get("name") or "",
        "build": f"{len(f['config']['checks'])} automatic check(s)" if built else "",
        "paths": ", ".join(f["journeys"][:4]),
        "look": "chosen for every screen",
        "launch": f"passed {_ago(launch['ts'])}" if launch else "",
        "online": (dep or {}).get("url") or "",
    }
    ids = NO_SCREENS if built and not f["web"] else [s[0] for s in STAGES]
    out, here = [], False
    for sid, title, about in STAGES:
        if sid not in ids:
            continue
        state = "done" if finished[sid] else "todo" if here else "here"
        here = here or state == "here"
        out.append({"n": len(out) + 1, "id": sid, "title": title, "about": about, "state": state,
                    "note": notes.get(sid, "") if state == "done" else ""})
    return out


def map_lines(f):
    stages = stage_map(f)
    here = next(s for s in stages if s["state"] == "here")
    name = (f["plan"] or {}).get("name") or f["root"]
    lines = [f"{name} — step {here['n']} of {len(stages)}"]
    for s in stages:
        mark = {"done": "✓", "here": "▶", "todo": " "}[s["state"]]
        tail = s["note"] if s["state"] == "done" else ("← you are here · " if s["state"] == "here" else "") + s["about"]
        lines.append(f"  {mark} {s['n']}. {s['title']:<33} {tail}".rstrip())
    return lines


def report(f):
    step, what, command = next_step(f)
    return map_lines(f) + ["", f"  next: {what}" + (f"  →  {command}" if command else ""), "", "details:"] + detail_lines(f)


def detail_lines(f):
    """The same state in the tools' own words, for whoever wants them."""
    cfg = f["config"]
    lines = [f"  jigkit — {f['root']}" + (f" @ {f['head']}" if f["head"] else "")]
    if f["plan"]:
        p = f["plan"]
        state = f"{p['missing']} answer(s) missing" if p["missing"] else (
            ", ".join(x for x in (f"{p['ready']} ready", f"{p['recipe']} recipe" if p.get("recipe") else "", f"{p['guided']} guided" if p.get("guided") else "") if x)
            if (p.get("guided") or p.get("recipe")) else f"{p['ready']} part(s), all verified")
        lines.append(f"  {'!' if p['missing'] else '✓'} plan       {p['name'] or 'untitled'} · {state}")
    if f.get("config_error"):
        lines.append(f"  ✗ setup      {f['config_error']}")
    elif cfg:
        lines.append(f"  ✓ setup      {len(cfg['checks'])} check(s): " + ", ".join(c["name"] for c in cfg["checks"]))
    else:
        lines.append("  · setup      not done")
    if f["journeys"]:
        r = f["references"] or {}
        refs_state = "references ✓" if not (r.get("problems") or r.get("missing")) else \
            f"references: {r.get('missing', 0)} screen(s) without one, {r.get('problems', 0)} problem(s)"
        lines.append(f"  ✓ journeys   {len(f['journeys'])} ({', '.join(f['journeys'][:4])}) · {refs_state}")
    elif f["web"]:
        lines.append("  · journeys   none")
    for kind in ("done", "launch", "deploy"):
        if kind in ("launch", "deploy") and not f["web"]:
            continue
        last = f[f"last_{kind}"]
        if not last:
            lines.append(f"  · {kind:<10} never run")
            continue
        ok = last["verdict"] == verdict.APPROVED
        extra = f" · {f['changes']} file(s) changed since" if kind == "done" and f["changes"] and not done_is_current(f) else ""
        lines.append(f"  {'✓' if ok else '!'} {kind:<10} last: {last['verdict'].upper()} {_ago(last['ts'])}{extra}")
    return lines
