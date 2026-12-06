"""Command line used by the jigkit skills.

  detect                         propose checks from manifest files
  config show | write-detected | write --file F
  done [--base REF] [--only a,b] [--accept-test-changes REASON] [--claimed-done] [--no-history]
  weaken [--base REF]            weakened-test findings only
  journey                        check journeys/*.md and show the serving pattern for each data row
  refs [board]                   references picked per journey step; board writes references/board.html
  launch [--url URL] [--no-history]  launch readiness: SEO, share previews, 404, icon, security headers, legal pages
  log-fix --file F               append a fix record (JSON) to history
  history [--stats] [--last N]
  lessons [--min N] | lessons --decide KEY --as promoted|dismissed --text T   repeated rejection reasons → rule candidates
  doctor
  status                         where this project stands and the one thing to do next (reads only)
  plan                           read product.md (the start interview) and show the environment it leads to
  new [--stack S]                create the project here from the plan's ready stack; exit 3 names the failed step
  deploy [--url URL]             before: is it ready to go online, and the steps; after: check the live address
  screen [--url URL]             what a person sees at 1440/768/390: headlines, overflow, contrast, tap targets, images, screenshots
  hook stop                      Stop hook: reads the hook payload on stdin; blocks the turn when `done` rejects

Add --json for machine-readable output. `done` exits 0 approved, 1 rejected, 2 unverified, 3 setup error.
"""
import argparse
import json
import os
import sys
import time
from pathlib import Path

from . import before, checks, config, deploy, detect, doctor, gitutil, history, journey, launch, lessons, new, plan, plain, refs, screen, status, verdict, weaken

FIX_CAUSES = {"requirement-missed", "design-missed", "implementation-bug", "data", "deploy-environment",
              "external-service", "misunderstanding", "not-a-bug", "other"}


def _out(args, data, text):
    if args.json:
        print(json.dumps(data, ensure_ascii=False, indent=1))
    else:
        print(text)


def _root(args):
    root = gitutil.repo_root(args.root)
    if not root:
        raise SystemExit("jigkit: not inside a git repository")
    return root


def _folder(args):
    """The project folder even before it is a git repository: where a newcomer stands when they start."""
    return gitutil.repo_root(args.root) or Path(args.root).resolve()


def cmd_detect(args):
    root = _root(args)
    found = detect.detect(root)
    lines = [f"stack: {', '.join(found['stacks']) or 'unknown'} · deploy: {found['deploy']} · host: {gitutil.remote_host(root)}"]
    lines += [f"  {c['name']:<16} {c['run']:<34} ({c.get('cwd', '.')})  ← {c['why']}" for c in found["checks"]]
    lines += [f"  {c['name']:<16} {c['run']:<34} ({c.get('cwd', '.')})  ← {c['why']}  [optional]" for c in found["optional"]]
    if not found["checks"]:
        lines.append("  no checks found — tell jigkit how you test, build or lint")
    lines += [f"  ! {w}" for w in found["warnings"]]
    _out(args, {**found, "host": gitutil.remote_host(root)}, "\n".join(lines))
    return 0


def cmd_config(args):
    root = _root(args)
    if args.action == "show":
        cfg = config.load(root)
        _out(args, cfg, json.dumps(cfg, ensure_ascii=False, indent=2) if cfg else "no .jigkit/config.json — run /jigkit setup")
        return 0 if cfg else 3
    if args.action == "write-detected":
        found = detect.detect(root)
        include = set(args.include.split(",")) if args.include else set()
        unknown = include - {c["name"] for c in found["optional"]}
        if unknown:
            raise ValueError(f"not an optional check: {', '.join(sorted(unknown))}")
        chosen = found["checks"] + [c for c in found["optional"] if c["name"] in include]
        data = {"checks": [{k: v for k, v in c.items() if k != "why"} for c in chosen],
                "stacks": found["stacks"], "deploy": found["deploy"], "host": gitutil.remote_host(root)}
    else:
        if not args.file:
            raise SystemExit("config write needs --file")
        data = json.loads(Path(args.file).read_text(encoding="utf-8"))
    p = config.save(root, data)
    config.load(root)  # validate what was written
    _ensure_gitattributes(root)
    _out(args, {"written": str(p)}, f"written: {p.relative_to(root).as_posix()}")
    return 0


def _ensure_gitattributes(root):
    """History is append-only; union merge keeps every line from both branches instead of conflicting."""
    ga = Path(root) / ".gitattributes"
    line = ".jigkit/history.jsonl merge=union"
    text = ga.read_text(encoding="utf-8") if ga.exists() else ""
    if line not in text:
        with ga.open("w", encoding="utf-8", newline="\n") as f:
            f.write(text + ("" if text.endswith("\n") or not text else "\n") + line + "\n")


def _findings(root, base_arg):
    base = gitutil.comparison_base(root, base_arg)
    diff, _ = gitutil.change_diff(root, base)

    def read(path, side):  # before = the base commit, after = the working tree
        if side == "old":
            r = gitutil.git(root, "show", f"{base}:{path}") if base else None
            return r.stdout if r is not None and r.returncode == 0 else None
        p = Path(root) / path
        return p.read_text(encoding="utf-8", errors="replace") if p.is_file() else None

    return base, weaken.find(diff, read) + journey.weakened(diff, read)


def cmd_weaken(args):
    root = _root(args)
    base, found = _findings(root, args.base)
    text = "\n".join(f"  {'!' if w['severity'] == 'block' else '~'} {w['kind']:<20} {w['file']}: {w['detail']}"
                     for w in found) or "  no weakened tests"
    _out(args, {"base": base, "weakened": found}, f"compared with {base}\n{text}")
    return 0


def run_done(root, cfg, base_arg=None, only=None, accept_reason=None, claimed_done=False, no_history=False,
             trigger=None):
    """The evidence gate. Returns (verdict, record, report lines)."""
    started = time.monotonic()
    base, weakened = _findings(root, base_arg)
    results = checks.run_all(cfg["checks"], root, cfg.get("timeout", config.DEFAULT_TIMEOUT), only)
    if not only or "journey" in only:
        results = _journey_result(root, cfg) + results
    # The tests as they were, on the code as it is: only worth asking when the tests as they are pass.
    tests_now = [r for r in results if r.get("ran") and r["name"].split(":")[0] in verdict.TEST_NAMES]
    earlier = []
    if tests_now and all(r.get("exit") == 0 for r in tests_now):
        diff, untracked = gitutil.change_diff(root, base)
        finding, earlier = before.run(root, base, diff, untracked, cfg["checks"],
                                      cfg.get("timeout", config.DEFAULT_TIMEOUT), only)
        if finding:
            weakened = weakened + [finding]
    result, reasons = verdict.decide(results, weakened, accept_reason)
    tested = verdict.tests_ran(results)
    if result == verdict.APPROVED and not tested:
        reasons.append("no test ran — this approval covers build/lint only, not behaviour")
    total = time.monotonic() - started
    overhead = round(max(total - sum(r.get("seconds", 0) for r in results + earlier), 0), 3)
    summary = lambda r: {k: r.get(k) for k in ("name", "run", "cwd", "ran", "exit", "timed_out", "seconds")}
    record = {"kind": "done", "verdict": result, "reasons": reasons, "head": gitutil.head(root), "base": base,
              "change": gitutil.change_id(root, base),
              "checks": [summary(r) for r in results], "before": [summary(r) for r in earlier],
              "weakened": weakened, "accepted_test_changes": accept_reason, "claimed_done": claimed_done,
              "tested": tested, "total_seconds": round(total, 3), "overhead_seconds": overhead,
              "plain": [{"what": w, "next": n} for w, n in plain.lines(result, results, weakened, tested)]}
    if trigger:
        record["trigger"] = trigger
    if not no_history:
        history.append(root, record)
    mark = {"approved": "APPROVED ✓" if tested else "APPROVED ✓ (no tests — build/lint only)",
            "rejected": "REJECTED ✗", "unverified": "UNVERIFIED ?"}[result]
    lines = [f"jigkit done — {mark}"]
    for r in results + earlier:
        state = "skipped" if not r["ran"] else ("timeout" if r.get("timed_out") else ("pass" if r["exit"] == 0 else f"fail (exit {r['exit']})"))
        lines.append(f"  {'✓' if r.get('exit') == 0 else '✗'} {r['name']:<16} {state:<12} {r.get('seconds', 0):>7.1f}s   {r['run']}")
    for w in weakened:  # ! blocks approval, ~ is shown for review only
        lines.append(f"  {'!' if w['severity'] == 'block' else '~'} {w['kind']:<20} {w['file']}: {w['detail']}")
    lines += [f"  why: {x}" for x in reasons]
    lines.append("  in plain words:")
    for p in record["plain"]:
        lines += [f"    {p['what']}", f"    → {p['next']}"]
    for r in results + earlier:
        if r.get("ran") and r.get("exit") != 0 and r.get("tail"):
            lines += [f"  --- {r['name']} (last lines) ---"] + ["  " + l for l in r["tail"].splitlines()]
    record["tails"] = {r["name"]: r.get("tail") for r in results + earlier}
    return result, record, lines


def _load_config(root):
    """The project's config, or (None, exit code 3 message)."""
    try:
        cfg = config.load(root)
    except ValueError as e:
        return None, f"jigkit: {e}"
    if cfg is None:
        return None, "jigkit: no .jigkit/config.json — run /jigkit setup first"
    return cfg, None


def cmd_done(args):
    root = _root(args)
    cfg, problem = _load_config(root)
    if problem:
        print(problem, file=sys.stderr)
        return 3
    only = set(args.only.split(",")) if args.only else None
    result, record, lines = run_done(root, cfg, args.base, only, args.accept_test_changes, args.claimed_done,
                                     args.no_history)
    if result == verdict.REJECTED:
        # a reason that rejected before is a rule waiting to be written — say so where the assistant will read it
        repeated = [c for c in lessons.candidates(history.read(root), lessons.read_decisions(root))
                    if c["key"] in lessons.keys_of(record)]
        record["lesson_candidates"] = repeated
        for c in repeated:
            lines.append(f"lesson: {c['key']} rejected ×{c['count']} — {c['suggestion']}")
    _out(args, record, "\n".join(lines))
    return verdict.EXIT_CODE[result]


def cmd_lessons(args):
    root = _root(args)
    if args.decide:
        from datetime import datetime, timezone
        entry = lessons.decide(root, args.decide, args.outcome, args.text, datetime.now(timezone.utc).isoformat(timespec="seconds"))
        _out(args, entry, f"recorded: {entry['key']} {entry['outcome']}" + (f" — {entry['text']}" if entry["text"] else ""))
        return 0
    cands = lessons.candidates(history.read(root), lessons.read_decisions(root), args.min)
    _out(args, cands, "\n".join(lessons.lines(cands)))
    return 0


def _journey_result(root, cfg):
    """Journeys are checked by reading files: a broken journey rejects like a failing check."""
    t0 = time.monotonic()
    found, problems = journey.check(root, cfg["checks"])
    if not found:
        return []
    return [{"name": "journey", "run": f"jigkit {journey.FOLDER}/*.md", "cwd": ".", "ran": True,
             "exit": 1 if problems else 0, "timed_out": False, "seconds": round(time.monotonic() - t0, 2),
             "tail": "\n".join(problems)}]


def cmd_journey(args):
    root = _root(args)
    cfg = config.load(root) or {"checks": []}
    found, problems = journey.check(root, cfg["checks"])
    stack = journey.pattern_stack(detect.detect(root)["stacks"], root)
    for j in found:
        for d in j["data"]:
            d["pattern"] = journey.PATTERNS.get(stack, {}).get(d["when"])
    lines = []
    for j in found:
        lines.append(f"{j['id']} — {j['title']}")
        for s in j["steps"]:
            lines.append(f"  {s['id']:<14} {s['screen'] or '-':<22} {s['user']}")
            for d in (d for d in j["data"] if d["step"] == s["id"]):
                lines.append(f"      {d['data']:<26} {d['when']:<7} {d.get('pattern') or ''}")
    if not found:
        lines.append(f"no {journey.FOLDER}/*.md — nothing to check")
    lines += [f"  ✗ {p}" for p in problems]
    if found and not problems:
        lines.append("  ✓ every screen, funnel event and journey test is in place")
    _out(args, {"journeys": found, "problems": problems, "stack": stack}, "\n".join(lines))
    return 1 if problems else 0


def cmd_refs(args):
    root = _root(args)
    if args.action == "board":
        p = refs.write_board(root)
        _out(args, {"written": str(p)}, f"written: {p.relative_to(root).as_posix()} — open it in a browser")
        return 0
    journeys, picked, problems, missing = refs.collect(root)
    candidates, _ = refs.load_candidates(root)
    lines = []
    for j in journeys:
        rows = picked.get(j["id"], [])
        lines.append(f"{j['id']} — {j['title']}")
        if candidates.get(j["id"]):
            lines.append(f"  {len(candidates[j['id']])} candidate(s) gathered — open the board "
                         f"(`jk refs board`) and pick by number")
        for s in (s for s in j["steps"] if s["screen"] and s["screen"] != "-"):
            mine = [r for r in rows if r["step"] == s["id"]]
            if not mine:
                look = ", ".join(f'"{p}"' for p in refs.phrases(s))
                lines.append(f"  · {s['id']:<14} needs a reference — search {look} on "
                             + ", ".join(u.split("//")[1] for _, u, _ in refs.STEP_SOURCES))
            for r in mine:
                lines.append(f"  ✓ {s['id']:<14} {r['take']}" if r["link"] == "-"
                             else f"  ✓ {s['id']:<14} {r['from']}: {r['take']}")
    lines += [f"  ✗ {p}" for p in problems]
    if journeys and not problems and not missing:
        lines.append("  ✓ every screen has references from at least 2 products — next: draft screens")
    _out(args, {"journeys": [j["id"] for j in journeys], "references": picked, "problems": problems,
                "missing": missing}, "\n".join(lines))
    return 1 if problems or missing else 0


def cmd_launch(args):
    """Launch readiness of the built site: local production build by default, or a live address with --url."""
    started = time.monotonic()
    root = _root(args)
    cfg = config.load(root) or {}
    setup_tail = ""
    if args.url:
        target, report = args.url, launch.audit(args.url)
    else:
        build, start = launch.serve_commands(root, cfg, detect.detect(root)["stacks"])
        if not start:
            print("jigkit: no way to start this site found — pass --url <address>, or set "
                  '"launch": {"build": "…", "start": "… {port}"} in .jigkit/config.json', file=sys.stderr)
            return 3
        with launch.serve(root, build, start) as (base, tail):
            target, setup_tail = base or "(local build)", tail
            report = launch.audit(base) if base else None
    findings = report["findings"] if report else []
    deferred = launch.defer_address(findings) if not args.url else []
    blocks = [f for f in findings if f["severity"] == "block"]
    if report is None:
        result, reasons = verdict.REJECTED, [setup_tail.splitlines()[0]]
    elif not report["reached"]:
        result, reasons = verdict.UNVERIFIED, ["the site did not answer — nothing was checked"]
    elif blocks:
        result, reasons = verdict.REJECTED, [f"{len({f['id'] for f in blocks})} launch requirement(s) missing"]
    else:
        result, reasons = verdict.APPROVED, [f"{len(report['pages'])} page(s) and the site-wide requirements checked",
                                             launch.NOT_CHECKED]
        if deferred:
            reasons.insert(1, "the public address is checked after it is online (/jigkit:deploy), not here")
    record = {"kind": "launch", "verdict": result, "reasons": reasons, "target": target, "head": gitutil.head(root),
              "deferred": deferred,
              "pages": report["pages"] if report else [], "findings": findings,
              "total_seconds": round(time.monotonic() - started, 3)}
    if not args.no_history:
        history.append(root, record)
    mark = {"approved": "APPROVED ✓", "rejected": "REJECTED ✗", "unverified": "UNVERIFIED ?"}[result]
    lines = [f"jigkit launch — {mark}   ({len(record['pages'])} page(s) at {target})"]
    by_id = {}
    for f in findings:
        by_id.setdefault((f["severity"], f["id"]), []).append(f)
    for (severity, fid), group in sorted(by_id.items(), key=lambda x: (("block", "later", "warn").index(x[0][0]), x[0][1])):
        spots = list(dict.fromkeys(f["where"] + (f" ({f['detail']})" if f["detail"] else "") for f in group))
        where = ", ".join(spots[:3]) + (f" and {len(spots) - 3} more" if len(spots) > 3 else "")  # --json has all
        why, fix = launch.LATER if severity == "later" else launch.EXPLAIN.get(fid, ("", ""))
        lines += [f"  {dict(block='✗', later='→', warn='~')[severity]} {fid:<22} {where}", f"      why: {why}", f"      fix: {fix}"]
    lines += [f"  why: {r}" for r in reasons]
    if setup_tail:
        lines += ["  " + l for l in setup_tail.splitlines()]
    _out(args, {**record, "explain": {fid: launch.EXPLAIN.get(fid) for _, fid in by_id}}, "\n".join(lines))
    return verdict.EXIT_CODE[result]


def cmd_log_fix(args):
    root = _root(args)
    entry = json.loads(Path(args.file).read_text(encoding="utf-8"))
    if entry.get("cause") and entry["cause"] not in FIX_CAUSES:
        raise SystemExit(f"cause must be one of: {', '.join(sorted(FIX_CAUSES))}")
    for key in ("request", "verdict"):
        if not entry.get(key):
            raise SystemExit(f"fix record needs '{key}'")
    rec = history.append(root, {"kind": "fix", **entry})
    _out(args, rec, f"recorded fix at {rec['ts']}")
    return 0


def cmd_history(args):
    root = _root(args)
    records = history.read(root)
    if args.stats:
        s = history.stats(records)
        text = (f"done runs: {s['runs']} · verdicts: {s['verdicts']} · said finished but not approved: "
                f"{s['claimed_done_but_not_approved']} · approved without tests: {s['approved_without_tests']} · "
                f"runs with weakened tests: {s['weakened_runs']}\n"
                f"fixes: {s['fixes']} · causes: {s['causes']} · jigkit overhead median/max: {s['overhead_median']}s / {s['overhead_max']}s")
        _out(args, s, text)
        return 0
    last = records[-args.last:] if args.last else records
    text = "\n".join(f"{r.get('ts')} {r.get('kind'):<5} {r.get('verdict', ''):<11} {', '.join(r.get('reasons', []))[:100] or r.get('request', '')[:100]}" for r in last)
    _out(args, last, text or "no history yet")
    return 0


STOP_BLOCKS_MAX = 3  # consecutive blocks per session before the turn is allowed to end anyway


def _stop_cache(root):
    """One file per project. A single shared file was overwritten when sessions in different projects
    stopped at the same moment (read, modify, write), and a block counter got lost."""
    import hashlib
    key = hashlib.sha256(str(root).encode("utf-8")).hexdigest()[:16]
    return Path(os.environ.get("JIGKIT_HOME") or (Path.home() / ".jigkit")) / "stop" / f"{key}.json"


def cmd_hook(args):
    """Stop hook (Claude Code): the turn may not end on changes that `done` rejects.

    Reads the hook payload from stdin, runs `done` when something changed since the last approval,
    and prints {"decision": "block", "reason": …} when the verdict is REJECTED. Always exits 0: a
    project without jigkit, without changes, or whose checks cannot run never blocks. Each session
    is blocked at most STOP_BLOCKS_MAX times in a row, so a check that cannot pass does not trap it."""
    try:
        payload = json.loads(sys.stdin.read() or "{}")
    except ValueError:
        payload = {}
    root = gitutil.repo_root(payload.get("cwd") or args.root)
    if not root:
        return 0
    cfg, problem = _load_config(root)
    if problem:
        return 0
    base = gitutil.comparison_base(root, None)
    print_ = gitutil.change_id(root, base)  # .jigkit is left out: history grows with every run
    if not print_:
        return 0
    cache_file = _stop_cache(root)
    try:
        entry = json.loads(cache_file.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        entry = {}
    session = payload.get("session_id") or ""
    if entry.get("fingerprint") == print_ and entry.get("verdict") == verdict.APPROVED:
        return 0  # the same change was approved already
    blocks = entry.get("blocks", 0) if entry.get("session") == session else 0
    if blocks >= STOP_BLOCKS_MAX:
        return 0
    result, record, lines = run_done(root, cfg, claimed_done=True, trigger="stop-hook")
    blocked = result == verdict.REJECTED
    entry = {"root": str(root), "fingerprint": print_, "verdict": result, "session": session,
             "blocks": blocks + 1 if blocked else 0}
    try:
        cache_file.parent.mkdir(parents=True, exist_ok=True)
        cache_file.write_text(json.dumps(entry), encoding="utf-8")
    except OSError:
        pass
    if blocked:
        reason = "\n".join(lines) + ("\n\njigkit blocked the end of this turn: the change is not approved. "
                                     "Do not tell the user the work is done. Fix the cause (never weaken or delete "
                                     "tests, never loosen .jigkit/config.json), then run /jigkit:done again. If a "
                                     "test change is intended, ask the user for the reason.")
        print(json.dumps({"decision": "block", "reason": reason}, ensure_ascii=False))
    return 0


def cmd_plan(args):
    root = _folder(args)
    product = plan.load(root)
    if product is None:
        _out(args, {"product": None}, f"no {plan.FILE} — run the start interview (/jigkit:plan)")
        return 1
    missing = plan.problems(product)
    env = plan.derive(product["answers"]) if not missing else []
    _out(args, {"product": product, "missing": missing, "environment": env, "summary": plan.summary(env) if env else None},
         "\n".join(plan.report(product, env, missing)))
    return 1 if missing else 0


def cmd_new(args):
    target = Path(args.root).resolve()
    product = plan.load(target)
    stack = args.stack
    env = plan.derive(product["answers"]) if product is not None and not plan.problems(product) else []
    if not stack and product is not None:
        app = next((e for e in env if e["part"] == "app"), None)
        if app is None:
            print(f"jigkit: finish the interview first — `jk plan` lists what is missing", file=sys.stderr)
            return 3
        stack = app["choice"]
    if not stack:
        print("jigkit: no product.md here — run /jigkit:plan first, or pass --stack nextjs", file=sys.stderr)
        return 3
    report = new.run(target, stack, product, log=None if args.json else lambda m: print(m, flush=True), parts=new.parts_for(env))
    _out(args, {"stack": stack, "target": str(target), **report}, "\n".join(new.report_lines(target, stack, report)))
    return 0 if report["ok"] else 3


def cmd_deploy(args):
    root = _root(args)
    if args.url:
        try:
            cfg = config.load(root)
        except ValueError:
            cfg = None
        result, report = deploy.verify(args.url, root, cfg)
        rec = deploy.record(root, args.url, result, report) if not args.no_history else None
        mark = {"approved": "APPROVED ✓", "rejected": "REJECTED ✗", "unverified": "UNVERIFIED ?"}[result]
        lines = [f"jigkit deploy — {mark}   ({len(report['pages'])} page(s) at {args.url}, {len(report.get('journeys', []))} journey check(s))"]
        for j in report.get("journeys", []):
            state = "skipped" if not j["ran"] else ("timeout" if j.get("timed_out") else ("pass" if j["exit"] == 0 else f"fail (exit {j['exit']})"))
            lines.append(f"  {'✓' if j.get('exit') == 0 else '✗'} {j['name']:<16} {state:<12} {j.get('seconds') or 0:>7.1f}s   on {args.url}")
        by_id = {}
        for x in report["findings"]:
            by_id.setdefault((x["severity"], x["id"]), []).append(x)
        for (severity, fid), group in sorted(by_id.items(), key=lambda x: (x[0][0] != "block", x[0][1])):
            where = ", ".join(dict.fromkeys(g["where"] for g in group))[:120]
            why, fix = launch.EXPLAIN.get(fid) or deploy.EXPLAIN.get(fid, ("", ""))
            lines += [f"  {'✗' if severity == 'block' else '~'} {fid:<22} {where}", f"      why: {why}", f"      fix: {fix}"]
        for j in report.get("journeys", []):  # the step that broke is in the test's last lines
            if j.get("ran") and j.get("exit") != 0 and j.get("tail"):
                lines += [f"  --- {j['name']} (last lines) ---"] + ["  " + l for l in j["tail"].splitlines()]
        if result == verdict.APPROVED:
            walked = [j for j in report.get("journeys", []) if j["ran"]]
            lines.append("  why: the live site answers and passes the launch checks" + (f" and {len(walked)} journey check(s) walked it" if walked else "; no journey check is configured, so nothing walked it"))
            lines.append("  " + launch.NOT_CHECKED)
        elif result == verdict.UNVERIFIED:
            lines.append("  why: the address did not answer — nothing was checked")
        _out(args, {"url": args.url, "verdict": result, **report}, "\n".join(lines))
        return verdict.EXIT_CODE[result]
    cfg = config.load(root) or {}
    product = plan.load(root)
    env = plan.derive(product["answers"]) if product and not plan.problems(product) else []
    hosting = deploy.hosting_for(root, cfg, env)
    if not hosting:
        print("jigkit: no guided hosting for this project yet — plan marks it guided; ask the assistant for the host's own steps",
              file=sys.stderr)
        return 3
    findings, facts = deploy.readiness(root)
    blocks = [x for x in findings if x["severity"] == "block"]
    ready = not blocks
    lines = [f"jigkit deploy — {'READY ✓' if ready else 'NOT READY ✗'}   ({deploy.HOSTS[hosting]['name']}, {facts['repo'] or 'no repository'})"]
    for x in findings:
        why, fix = deploy.EXPLAIN.get(x["id"], ("", ""))
        lines += [f"  {'✗' if x['severity'] == 'block' else '~'} {x['id']:<12} {x['detail']}", f"      why: {why}", f"      fix: {fix}"]
    lines.append(f"  settings the host will ask for: {', '.join(facts['env']) if facts['env'] else 'none'}")
    if ready:
        lines.append("  steps (a person does these; jigkit does not press Deploy):")
        for i, s in enumerate(deploy.steps(hosting, facts), 1):
            lines += [f"  {i}. {s['title']}", f"     {s['what']}"]
    _out(args, {"hosting": hosting, "ready": ready, "findings": findings, "env": facts["env"], "repo": facts["repo"],
                "steps": deploy.steps(hosting, facts) if ready else []}, "\n".join(lines))
    return 0 if ready else 1


def cmd_screen(args):
    """What a person sees, measured in the project's own browser at three widths."""
    started = time.monotonic()
    root = _root(args)
    cfg = config.load(root) or {}
    if not screen.playwright_core(root):
        print("jigkit: " + screen.run(root, "")[1], file=sys.stderr)
        return 3
    setup_tail, measures, problem = "", [], None
    if args.url:
        target = args.url
        measures, problem = screen.run(root, args.url)
    else:
        build, start = launch.serve_commands(root, cfg, detect.detect(root)["stacks"])
        if not start:
            print("jigkit: no way to start this site found — pass --url <address>, or set "
                  '"launch": {"build": "…", "start": "… {port}"} in .jigkit/config.json', file=sys.stderr)
            return 3
        with launch.serve(root, build, start) as (base, tail):
            target, setup_tail = base or "(local build)", tail
            if base:
                measures, problem = screen.run(root, base)
    findings = screen.findings_from(measures) if measures else []
    blocks = [f for f in findings if f["severity"] == "block"]
    if problem or not measures:
        result, reasons = verdict.UNVERIFIED, [problem or setup_tail.splitlines()[0] if (problem or setup_tail) else "nothing was measured"]
    elif blocks:
        result, reasons = verdict.REJECTED, [f"{len({f['id'] for f in blocks})} kind(s) of screen problem"]
    else:
        result, reasons = verdict.APPROVED, [f"{len(measures)} page-width(s) measured, nothing measurable is broken"]
    shots = [m["shot"] for m in measures if m.get("ok")]
    record = {"kind": "screen", "verdict": result, "reasons": reasons, "target": target, "head": gitutil.head(root),
              "findings": findings, "screens": shots, "total_seconds": round(time.monotonic() - started, 3)}
    if not args.no_history:
        history.append(root, record)
    mark = {"approved": "APPROVED ✓", "rejected": "REJECTED ✗", "unverified": "UNVERIFIED ?"}[result]
    widths = sorted({m["width"] for m in measures})
    lines = [f"jigkit screen — {mark}   ({len({m['url'] for m in measures})} page(s) × {', '.join(map(str, widths)) or '-'} px at {target})"]
    by_id = {}
    for f in findings:
        by_id.setdefault((f["severity"], f["id"]), []).append(f)
    for (severity, fid), group in sorted(by_id.items(), key=lambda x: (x[0][0] != "block", x[0][1])):
        spots = list(dict.fromkeys(f["where"] + (f" ({f['detail']})" if f["detail"] else "") for f in group))
        where = ", ".join(spots[:3]) + (f" and {len(spots) - 3} more" if len(spots) > 3 else "")
        why, fix = screen.EXPLAIN.get(fid, ("", ""))
        lines += [f"  {'✗' if severity == 'block' else '~'} {fid:<16} {where}", f"      why: {why}", f"      fix: {fix}"]
    lines += [f"  why: {r}" for r in reasons]
    if shots:
        lines.append(f"  screenshots: {Path(shots[0]).parent.relative_to(root).as_posix()}/ ({len(shots)} files) — look at them")
    lines.append("  not measured: whether the design is good, consistent or on brand — a person judges that from the screenshots")
    if setup_tail:
        lines += ["  " + l for l in setup_tail.splitlines()]
    _out(args, {**record, "explain": {fid: screen.EXPLAIN.get(fid) for _, fid in by_id}}, "\n".join(lines))
    return verdict.EXIT_CODE[result]


def cmd_status(args):
    f = status.facts(_folder(args))
    step, what, command = status.next_step(f)
    _out(args, {**f, "map": status.stage_map(f), "next": {"step": step, "what": what, "command": command}}, "\n".join(status.report(f)))
    return 0


def cmd_doctor(args):
    items = doctor.run(args.root)
    icon = {"ok": "✓", "warn": "!", "fail": "✗"}
    text = "\n".join(f"  {icon[i['status']]} {i['name']:<8} {i['detail']}" + (f"\n      → {i['fix']}" if i["fix"] else "") for i in items)
    _out(args, items, text)
    return 1 if any(i["status"] == "fail" for i in items) else 0


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass
    ap = argparse.ArgumentParser(prog="jigkit", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", default=".", help="a folder inside the repository (default: current folder)")
    ap.add_argument("--json", action="store_true")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("detect")
    p = sub.add_parser("config")
    p.add_argument("action", choices=["show", "write-detected", "write"])
    p.add_argument("--file")
    p.add_argument("--include", help="optional detected checks to add, e.g. e2e")
    sub.add_parser("journey")
    p = sub.add_parser("launch")
    p.add_argument("--url", help="check a live address instead of building and starting the site locally")
    p.add_argument("--no-history", action="store_true")
    p = sub.add_parser("refs")
    p.add_argument("action", nargs="?", choices=["check", "board"], default="check")
    for name in ("done", "weaken"):
        p = sub.add_parser(name)
        p.add_argument("--base")
        if name == "done":
            p.add_argument("--only")
            p.add_argument("--accept-test-changes", metavar="REASON")
            p.add_argument("--claimed-done", action="store_true", help="the AI said the work was finished before this run")
            p.add_argument("--no-history", action="store_true")
    p = sub.add_parser("log-fix")
    p.add_argument("--file", required=True)
    p = sub.add_parser("history")
    p.add_argument("--stats", action="store_true")
    p.add_argument("--last", type=int)
    p = sub.add_parser("lessons", help="rejection reasons that repeated — candidates for a rule")
    p.add_argument("--min", type=int, default=lessons.DEFAULT_MIN, help="how many rejections make a candidate (default 2)")
    p.add_argument("--decide", metavar="KEY", help="record the person's decision on a candidate")
    p.add_argument("--as", dest="outcome", choices=["promoted", "dismissed"])
    p.add_argument("--text", default="", help="the rule in the person's words, or why it was dismissed")
    sub.add_parser("doctor")
    sub.add_parser("status")
    sub.add_parser("plan")
    p = sub.add_parser("new")
    p.add_argument("--stack", help="override the stack from product.md (ready stacks only)")
    p = sub.add_parser("screen")
    p.add_argument("--url", help="check a live address instead of building and starting the site locally")
    p.add_argument("--no-history", action="store_true")
    p = sub.add_parser("deploy")
    p.add_argument("--url", help="the live address to check after deploying")
    p.add_argument("--no-history", action="store_true")
    p = sub.add_parser("hook")
    p.add_argument("event", choices=["stop"])
    # --json / --root are accepted before or after the sub-command
    argv = list(sys.argv[1:] if argv is None else argv)
    globals_ = [a for a in argv if a == "--json"]
    rest = [a for a in argv if a != "--json"]
    args = ap.parse_args(globals_ + rest)
    handler = {"detect": cmd_detect, "config": cmd_config, "done": cmd_done, "weaken": cmd_weaken, "journey": cmd_journey, "refs": cmd_refs, "launch": cmd_launch,
               "log-fix": cmd_log_fix, "history": cmd_history, "lessons": cmd_lessons, "doctor": cmd_doctor, "status": cmd_status, "plan": cmd_plan, "new": cmd_new, "deploy": cmd_deploy, "screen": cmd_screen, "hook": cmd_hook}[args.cmd]
    try:
        return handler(args)
    except ValueError as e:
        print(f"jigkit: {e}", file=sys.stderr)
        return 3
