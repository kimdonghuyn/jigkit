"""Where this project stands and the one thing to do next.

A person who is not a developer should not have to know six commands. `status` reads what is on disk
and in the history — nothing runs — and names the next step with the command that does it. The
order is the path a project walks: set up → journey → references → done → launch → live.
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


def report(f):
    cfg = f["config"]
    lines = [f"jigkit — {f['root']}" + (f" @ {f['head']}" if f["head"] else "")]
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
    step, what, command = next_step(f)
    lines.append(f"  next: {what}" + (f"  →  {command}" if command else ""))
    return lines
