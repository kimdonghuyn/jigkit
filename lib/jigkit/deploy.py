"""Going online. jigkit never presses the button; it checks before, explains the steps, and checks after.

Putting a site online spends the person's accounts and is hard to take back, so the deploy itself stays a
human step. What code can do around it:

  before  refuse to send work the gate did not approve, work that is not pushed, or a file of secrets;
          list exactly which settings the host will ask for (from `.env.example`)
  steps   the clicks, in plain words, for the hosting `plan` chose (today: Vercel for a website)
  after   read the live address the way `launch` does and record the result
"""
import re
from pathlib import Path

from . import checks, config, gitutil, history, launch, status, verdict

JOURNEY_CHECKS = ("e2e",)  # check names (before ":folder") that walk the site in a real browser
LIVE_ENV = ("JIGKIT_URL", "PLAYWRIGHT_BASE_URL", "BASE_URL")  # how the browser tests learn the live address

ENV_TEMPLATES = (".env.example", ".env.sample", ".env.template", ".env.local.example")
SECRET_FILES = re.compile(r"(^|/)\.env(\.local|\.production|\.development)?$")

# id → (why it matters, what to do). Plain words; the reader may not be a developer.
EXPLAIN = {
    "repository": ("The host takes the code from a GitHub repository; without one there is nothing to connect.",
                   "Create a repository on GitHub and push this project to it (the assistant can do this with you)."),
    "clean": ("Files changed on this computer that are not saved to git would be missing online.",
              "Commit the changes (or discard them), then run this again."),
    "pushed": ("Commits that exist only on this computer are not on GitHub, so the host cannot see them.",
               "Push: git push. Then run this again."),
    "approved": ("The gate has not approved the current change; going online with it means going online unverified.",
                 "Run /jigkit:done and fix what it reports."),
    "launch": ("The launch check has not approved the site: titles, share preview, legal pages or security headers are missing.",
               "Run /jigkit:launch and fix what it reports."),
    "secrets": ("A file of secrets is saved in git. Anyone who can read the repository can read the keys.",
                "Remove it from git (git rm --cached <file>), add it to .gitignore, and change the keys it contained."),
    "screen": ("Nobody has looked at the site at phone width with the screen check; a page can pass launch and still be broken to look at.",
               "Run /jigkit:screen and look at the screenshots."),
    "node": ("Without a pinned Node version the host may build with a different one than this computer.",
             "Add a .nvmrc file with the Node major version (for example 24)."),
    "journey": ("A user journey's browser test did not get through on the live site. Tests, reviews and the build all passed before — a change can still fail at the first real call.",
                "Fix what the journey hit (a setting missing on the host, a page that differs online), push, and run this again."),
    "journey-repeat": ("The same journey failed on the live site twice in a row. Trying again is not finding the cause.",
                       "Stop here and tell the person: what fails, both times, in plain words. The next step is theirs."),
}

HOSTS = {
    "vercel": {
        "name": "Vercel",
        "steps": [
            ("Sign in to Vercel with GitHub", "Open https://vercel.com and choose “Continue with GitHub”. Free plan is enough to start."),
            ("Import the repository", "Click “Add New… → Project”, pick {repo} from the list, and leave the framework as Next.js."),
            ("Add the settings", "Under “Environment Variables”, add {env}. Values come from the services you signed up for; "
                                 "never paste them anywhere else."),
            ("Deploy", "Click “Deploy” and wait for the green check (one to three minutes). Copy the address it shows "
                       "(something like https://{project}.vercel.app)."),
            ("Check the live site", "Run /jigkit:deploy --url <that address>. It reads the site the way search engines do."),
            ("Later: your own domain", "In the project’s “Domains” tab add the domain you bought; Vercel shows the two DNS "
                                       "records to set where you bought it. The site answers on both addresses."),
            ("If something goes wrong", "Every push to main deploys again. To go back, open “Deployments”, pick the last good "
                                        "one and choose “Instant Rollback”. Nothing is lost."),
        ],
    },
}


def env_keys(root):
    """Keys the host will ask for, from the project's `.env.example`-style files."""
    keys = []
    for name in ENV_TEMPLATES:
        p = Path(root) / name
        if p.is_file():
            for line in p.read_text(encoding="utf-8", errors="replace").splitlines():
                m = re.match(r"^\s*(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=", line)
                if m and m.group(1) not in keys:
                    keys.append(m.group(1))
    return keys


def hosting_for(root, cfg, plan_env):
    """The host to guide for: what `plan` chose, else what the project already uses, else Vercel for a Next.js site."""
    chosen = next((e["choice"] for e in plan_env if e["part"] == "hosting"), None)
    if chosen in HOSTS:
        return chosen
    if cfg.get("deploy") in HOSTS:
        return cfg["deploy"]
    if "nextjs" in (cfg.get("stacks") or []):
        return "vercel"
    return None


def readiness(root):
    """Findings before going online. Blocks stop the steps; warns are shown. Also returns the facts the steps need."""
    root = Path(root)
    f = status.facts(root)
    out = []

    def add(fid, severity, detail=""):
        out.append({"id": fid, "severity": severity, "detail": detail})

    remote = gitutil.git(root, "remote", "get-url", "origin").stdout.strip()
    if "github.com" not in remote:
        add("repository", "block", "no GitHub remote" if not remote else remote)
    porcelain = gitutil.git(root, "status", "--porcelain").stdout
    dirty = [l[3:] for l in porcelain.splitlines() if l and not l[3:].startswith(".jigkit/")]
    if dirty:
        add("clean", "block", f"{len(dirty)} file(s) not committed, e.g. {dirty[0]}")
    ahead = gitutil.git(root, "rev-list", "--count", "@{upstream}..HEAD")
    if ahead.returncode != 0:
        if remote:
            add("pushed", "block", "this branch has never been pushed")
    elif ahead.stdout.strip() not in ("", "0"):
        add("pushed", "block", f"{ahead.stdout.strip()} commit(s) not pushed")
    if f["changes"] and not status.done_is_current(f):
        add("approved", "block", "the current change has no approval from done")
    elif not f["last_done"]:
        add("approved", "block", "done has never run here")
    if not f["web"]:
        pass
    elif not f["last_launch"] or f["last_launch"]["verdict"] != verdict.APPROVED:
        add("launch", "block", "no approved launch check" if not f["last_launch"] else f"last launch: {f['last_launch']['verdict']}")
    tracked = gitutil.git(root, "ls-files").stdout.splitlines()
    secrets = [t for t in tracked if SECRET_FILES.search(t)]
    if secrets:
        add("secrets", "block", ", ".join(secrets[:3]))
    if f["web"] and not (root / ".nvmrc").exists():
        add("node", "warn", "no .nvmrc")
    if f["web"] and not any(r.get("kind") == "screen" and r.get("verdict") == verdict.APPROVED for r in history.read(root)):
        add("screen", "warn", "no approved screen check")
    repo = re.sub(r"^.*github\.com[:/]", "", remote).removesuffix(".git") if "github.com" in remote else None
    return out, {"remote": remote, "repo": repo, "env": env_keys(root), "web": f["web"], "facts": f}


def steps(hosting, facts):
    host = HOSTS[hosting]
    env = ", ".join(facts["env"]) if facts["env"] else "nothing — this project needs no settings yet"
    project = (facts["repo"] or "project").split("/")[-1]
    return [{"title": t, "what": w.format(repo=facts["repo"] or "your repository", env=env, project=project)}
            for t, w in host["steps"]]


def journeys_live(root, cfg, url):
    """Run the project's browser-test checks (`e2e`) against the live address. Only executed checks count."""
    if not cfg:
        return []
    wanted = [c for c in cfg.get("checks", []) if c["name"].split(":")[0] in JOURNEY_CHECKS]
    if not wanted:
        return []
    env = {k: url for k in LIVE_ENV}
    return checks.run_all(wanted, root, cfg.get("timeout", config.DEFAULT_TIMEOUT), extra_env=env)


def _journey_failed_last_time(root, url):
    last = [r for r in history.read(root) if r.get("kind") == "deploy" and r.get("url") == url]
    return bool(last) and any(x.get("id") == "journey" for x in last[-1].get("findings") or [])


def verify(url, root=None, cfg=None):
    """The live address, read as `launch` reads it, then the journeys walked on it. Returns (verdict, report)."""
    report = launch.audit(url)
    report["journeys"] = []
    if not report["reached"]:
        return verdict.UNVERIFIED, report
    if root is not None:
        results = journeys_live(root, cfg, url)
        report["journeys"] = [{k: r.get(k) for k in ("name", "run", "ran", "exit", "timed_out", "seconds", "tail")} for r in results]
        failed = [r for r in results if r.get("ran") and r.get("exit") != 0]
        for r in failed:
            how = "timed out" if r.get("timed_out") else f"exit {r.get('exit')}"
            report["findings"].append({"id": "journey", "severity": "block", "where": f"{r['name']} ({how})",
                                       "detail": (r.get("tail") or "")[-600:]})
        if failed and _journey_failed_last_time(root, url):
            report["findings"].append({"id": "journey-repeat", "severity": "block", "where": url,
                                       "detail": "the same journey failed on the previous deploy check too"})
    blocks = [x for x in report["findings"] if x["severity"] == "block"]
    return (verdict.REJECTED if blocks else verdict.APPROVED), report


def record(root, url, result, report):
    return history.append(root, {"kind": "deploy", "url": url, "verdict": result, "head": gitutil.head(root),
                                 "pages": report.get("pages", []), "findings": report.get("findings", []),
                                 "journeys": [{k: j.get(k) for k in ("name", "ran", "exit", "timed_out", "seconds")} for j in report.get("journeys", [])]})
