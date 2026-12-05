"""Create a project from the plan: the official generator, then jigkit's recipe, then the gate must approve.

A recipe is a fixed list of steps for one stack. Each step either finishes or stops the run with the
step's name and the last lines of what went wrong, so a person sees *where* it broke and nothing is
half-explained. The project only counts as created when `done` approves it — the same bar as any
other change.

Only stacks with a recipe here are "ready" in `plan`; everything else is guided and is not created by
this command.
"""
import json
import os
import re
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

from . import config, detect, gitutil, verdict

TEMPLATES = Path(__file__).resolve().parent / "stacks" / "templates"
# An LTS release (even major) from 22 on. Odd releases are not LTS and break the recipe's packages
# in small ways: on Node 23.7, jsdom's undici needs a zlib API that only 22.15+ / 23.8+ have, so every
# vitest worker died at start ("Cannot read properties of undefined (reading 'bind')").
NODE_LTS_MIN = 22
# npm below 10.9 crashes on vitest's peer dependencies ("Cannot read properties of null (reading 'edgesOut')",
# npm 10.8.2 with Node 23). Node LTS installers ship a newer npm; for anything older the install step runs
# a pinned npm through npx without touching the machine's npm.
NPM_MIN = (10, 9)
NPM_FALLBACK = "npx -y npm@11"
ALLOWED_BEFORE = {"product.md", ".git", ".jigkit", "journeys", "references", ".gitignore", ".DS_Store", "README.md"}

NEXTJS = {
    "generate": 'npx -y create-next-app@16.4.5 "{app}" --ts --tailwind --eslint --app --src-dir --import-alias "@/*" '
                "--use-npm --yes --disable-git --no-agent-feedback",
    "install": ["{npm} install --save-dev --save-exact --no-audit --no-fund @types/node@24 vitest@5.1.0 @vitejs/plugin-react@6.3.0 "
                "jsdom@31.0.0 @testing-library/react@16.3.3 @testing-library/dom @testing-library/jest-dom@7.0.1 @playwright/test@1.65.0",
                "npx playwright install chromium"],
    "scripts": {"test": "vitest run", "typecheck": "next typegen && tsc --noEmit", "e2e": "playwright test"},
    "gitignore": ["test-results/", "playwright-report/", "references/captures/", ".jigkit/screens/"],
    "include": ["e2e"],
}


# Parts: what `plan` chose beyond the app itself, when a recipe exists for it. A part is a folder of files
# laid over the generated app, packages to install, keys for .env.example, and pages search engines must
# not list. Its grade in `plan` is "recipe" until one real run (real keys, the whole journey) has been
# done and recorded — then "ready".
PARTS = {
    "supabase": {
        "choices": {"supabase-postgres", "supabase-auth"},
        "template": TEMPLATES / "parts" / "supabase",
        "install": "{npm} install --save-exact --no-audit --no-fund @supabase/supabase-js@2.119.0 @supabase/ssr@0.12.7 server-only@0.0.1",
        "env": [("NEXT_PUBLIC_SUPABASE_URL", "Supabase → Project Settings → API → Project URL"),
                ("NEXT_PUBLIC_SUPABASE_ANON_KEY", "Supabase → Project Settings → API → anon public key (never the service role key)")],
        "disallow": ["/login", "/account", "/auth/"],
        "rules": """
## Supabase (database and sign-in)

- `src/server/supabase.ts` is the only place that talks to Supabase on the server; `src/lib/supabase-browser.ts`
  in client components. Both use the public URL and the anon key. **The service-role key never goes in this app.**
- Every table lives in `supabase/migrations/*.sql` with row-level security on and a policy per action. Run
  new migrations in the Supabase SQL editor before relying on them.
- Sign-in is a magic link: `/login` → email → `/auth/callback` → `/account`. Pages behind sign-in use
  `privateMetadata()` and are disallowed in `robots.ts`.
- Keys live in `.env.local` (never committed) and, for the live site, in the host's environment settings.
""",
    },
    "toss": {
        "choices": {"toss-payments"},
        "template": TEMPLATES / "parts" / "toss",
        "install": "{npm} install --save-exact --no-audit --no-fund @tosspayments/tosspayments-sdk@2.10.0 server-only@0.0.1",
        "env": [("NEXT_PUBLIC_TOSS_CLIENT_KEY", "Toss Payments → developers.tosspayments.com → API keys → client key (test key until launch)"),
                ("TOSS_SECRET_KEY", "Toss Payments → API keys → secret key (server only; the live key only after the contract)")],
        "disallow": ["/pay"],
        "rules": """
## Toss Payments

- The browser shows Toss's widget (`src/app/pay/PayWidget.tsx`, client key). Money moves only when the server
  confirms with the secret key in `src/server/payments.ts`; the secret key never reaches the browser.
- The amount is decided by your order code, never by the link or the browser: before `confirmPayment`, read the
  expected amount from your own order record and refuse a mismatch (`/pay/success` has the comment where).
- Test keys for development; the live keys and the merchant contract come at launch. Refunds and cancellations are
  a person's decision: expose them as an action a person triggers, never automatic.
""",
    },
    "resend": {
        "choices": {"resend"},
        "template": TEMPLATES / "parts" / "resend",
        "install": "{npm} install --save-exact --no-audit --no-fund server-only@0.0.1",
        "env": [("RESEND_API_KEY", "Resend → API Keys → create (sending only)"),
                ("MAIL_FROM", "the sender, e.g. Shop <hello@yourdomain.com>; the domain is verified in Resend → Domains before launch")],
        "disallow": [],
        "rules": """
## Mail (Resend)

- `src/server/mail.ts` is the only place that sends email, through Resend's HTTP API; without a key it logs instead
  of sending, so development never emails real people.
- Send from a Server Action or `after()` (the journey's `later` timing), never from a page render. Every mail has a
  plain-text body; HTML is optional.
- Sign-in mail is sent by Supabase itself; this is for the app's own messages (confirmations, reminders).
""",
    },
}


def parts_for(plan_env):
    chosen = {e["choice"] for e in plan_env}
    return [name for name, part in PARTS.items() if part["choices"] & chosen]


class StepError(Exception):
    pass


def npm_command(version):
    """`npm`, or the pinned fallback when this machine's npm is too old to resolve the recipe's packages."""
    m = re.match(r"(\d+)\.(\d+)", version or "")
    return "npm" if m and (int(m.group(1)), int(m.group(2))) >= NPM_MIN else NPM_FALLBACK


def node_ok(version):
    """Node LTS 22 or newer: even major, at least NODE_LTS_MIN."""
    m = re.match(r"v?(\d+)", version or "")
    return bool(m) and int(m.group(1)) >= NODE_LTS_MIN and int(m.group(1)) % 2 == 0


def slug(name):
    s = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    return s or "app"


def _sh(command, cwd, timeout=900):
    env = dict(os.environ, CI="1")
    p = subprocess.run(command, shell=True, cwd=str(cwd), env=env, capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=timeout)
    out = ((p.stdout or "") + (p.stderr or "")).strip()
    return p.returncode, out


def _tail(text, n=15):
    return "\n".join(text.splitlines()[-n:])


# ---------------------------------------------------------------- steps (each takes the context dict)

def preflight(ctx):
    target = ctx["target"]
    problems = []
    for tool in ("node", "npm", "git"):
        if not shutil.which(tool):
            problems.append(f"{tool} not found — run /jigkit:doctor for how to install it")
    if shutil.which("node"):
        code, out = _sh("node --version", ".", timeout=30)
        if code != 0 or not node_ok(out):
            problems.append(f"Node LTS {NODE_LTS_MIN} or newer (an even version: 22, 24, …) is needed; found {out.strip() or 'nothing'} — "
                            "install the LTS from https://nodejs.org")
    if shutil.which("npm"):
        code, out = _sh("npm --version", ".", timeout=60)
        ctx["npm"] = npm_command(out if code == 0 else "")
        if ctx["npm"] != "npm":
            ctx["notes"].append(f"this machine's npm ({out.strip() or '?'}) is older than {'.'.join(map(str, NPM_MIN))}; "
                                f"the install ran a newer npm through npx instead. Updating helps later: npm install -g npm@latest")
    problems += folder_problems(target)
    if problems:
        raise StepError("\n".join(problems))


def folder_problems(target):
    if not target.exists():
        return []
    extra = sorted(p.name for p in target.iterdir() if p.name not in ALLOWED_BEFORE)
    return ["the folder already has files that are not jigkit's: " + ", ".join(extra[:8])
            + " — create the project in an empty folder"] if extra else []


def folder_check(ctx):
    """The folder half of preflight (the tool half needs this machine's node and npm)."""
    problems = folder_problems(ctx["target"])
    if problems:
        raise StepError("\n".join(problems))


def generate(ctx):
    tmp = Path(tempfile.mkdtemp(prefix="jigkit-new-"))
    app = tmp / "app"
    code, out = _sh(ctx["recipe"]["generate"].format(app=app), tmp, timeout=1200)
    if code != 0 or not (app / "package.json").exists():
        raise StepError("the official generator failed:\n" + _tail(out))
    target = ctx["target"]
    target.mkdir(parents=True, exist_ok=True)
    for item in app.iterdir():
        dest = target / item.name
        if item.name == ".gitignore" and dest.exists():
            dest.write_text(dest.read_text(encoding="utf-8").rstrip("\n") + "\n" + item.read_text(encoding="utf-8"), encoding="utf-8")
            continue
        if dest.exists():
            if dest.is_dir():
                shutil.rmtree(dest)
            else:
                dest.unlink()
        shutil.move(str(item), str(dest))
    shutil.rmtree(tmp, ignore_errors=True)


def overlay(ctx):
    """jigkit's files on top of the generated app: tests, journeys, CI, metadata, legal drafts, rules."""
    target, template = ctx["target"], ctx["template"]
    for src in template.rglob("*"):
        if src.is_dir() or src.name == "README.md":
            continue
        dest = target / src.relative_to(template)
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dest)
    pkg_path = target / "package.json"
    pkg = json.loads(pkg_path.read_text(encoding="utf-8"))
    pkg["name"] = slug(target.name)  # the generator ran in a temporary folder and named the package after it
    pkg.setdefault("scripts", {}).update(ctx["recipe"]["scripts"])
    with pkg_path.open("w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(pkg, indent=2) + "\n")
    gi = target / ".gitignore"
    text = gi.read_text(encoding="utf-8") if gi.exists() else ""
    missing = [l for l in ctx["recipe"]["gitignore"] if l not in text.splitlines()]
    if missing:
        with gi.open("a", encoding="utf-8", newline="\n") as f:
            f.write(("" if text.endswith("\n") or not text else "\n") + "\n# jigkit\n" + "\n".join(missing) + "\n")
    for name in ctx.get("parts", []):
        part = PARTS[name]
        for src in part["template"].rglob("*"):
            if src.is_dir():
                continue
            dest = target / src.relative_to(part["template"])
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dest)
        example = target / ".env.example"
        have = example.read_text(encoding="utf-8") if example.exists() else ""
        lines = [f"# {where}\n{key}=" for key, where in part["env"] if f"{key}=" not in have]
        if lines:
            with example.open("a", encoding="utf-8", newline="\n") as f:
                f.write(("" if have.endswith("\n") or not have else "\n") + "\n".join(lines) + "\n")
        robots = target / "src" / "app" / "robots.ts"
        if robots.exists() and part.get("disallow"):
            r = robots.read_text(encoding="utf-8")
            if "disallow: []" in r:
                robots.write_text(r.replace("disallow: []", "disallow: " + json.dumps(part["disallow"])), encoding="utf-8")
        claude = target / "CLAUDE.md"
        heading = next((l for l in part.get("rules", "").splitlines() if l.startswith("## ")), None)
        if claude.exists() and heading and heading not in claude.read_text(encoding="utf-8"):
            with claude.open("a", encoding="utf-8", newline="\n") as f:
                f.write(part["rules"])
    product = ctx.get("product") or {}
    site = target / "src" / "lib" / "site.ts"
    if site.exists():
        s = site.read_text(encoding="utf-8")
        if product.get("name"):
            s = s.replace("{{site name}}", product["name"].replace('"', '\\"'))
        what = (product.get("what") or "").replace('"', '\\"')
        if 50 <= len(what) <= 160:  # otherwise the placeholder stays and `launch` asks for a proper one
            s = re.sub(r"\{\{one or two sentences[^}]*\}\}", what, s)
        site.write_text(s, encoding="utf-8")
    name = product.get("name") or target.name
    (target / "README.md").write_text(
        f"# {name}\n\n{product.get('what', '')}\n\n"
        "Created by jigkit. Checks: `npm run lint`, `npm run typecheck`, `npm test`, `npm run build`, `npm run e2e` — "
        "or `/jigkit:done` for all of them with the evidence gate. Before going live: `/jigkit:launch`.\n",
        encoding="utf-8")


def install(ctx):
    commands = list(ctx["recipe"]["install"]) + [PARTS[n]["install"] for n in ctx.get("parts", [])]
    for command in commands:
        command = command.format(npm=ctx.get("npm", "npm"))
        code, out = _sh(command, ctx["target"], timeout=1200)
        if code != 0:
            raise StepError(f"install failed: {command}\n" + _tail(out))


def git_start(ctx):
    target = ctx["target"]
    if not (target / ".git").exists():
        if gitutil.git(target, "init", "-q", "-b", "main").returncode != 0:
            gitutil.git(target, "init", "-q")
            gitutil.git(target, "checkout", "-q", "-b", "main")
    ident = []
    if not gitutil.git(target, "config", "user.name").stdout.strip():
        ident = ["-c", "user.name=jigkit", "-c", "user.email=jigkit@localhost"]
        ctx["notes"].append("git has no name and email yet — this commit says 'jigkit'; set yours with "
                            "`git config user.name` and `git config user.email`")
    gitutil.git(target, "add", "-A")
    r = gitutil.git(target, *ident, "commit", "-q", "-m", f"jigkit new: {ctx['stack']} starter")
    if r.returncode != 0 and "nothing to commit" not in r.stdout + r.stderr:
        raise StepError("could not commit the starter:\n" + _tail(r.stderr))


def write_config(ctx):
    target = ctx["target"]
    found = detect.detect(target)
    chosen = found["checks"] + [c for c in found["optional"] if c["name"] in ctx["recipe"]["include"]]
    if not any(c["name"].split(":")[0] in verdict.TEST_NAMES for c in chosen):
        raise StepError("no test check was detected in the generated project — the recipe is broken")
    data = {"checks": [{k: v for k, v in c.items() if k != "why"} for c in chosen],
            "stacks": found["stacks"], "deploy": found["deploy"], "host": gitutil.remote_host(target)}
    config.save(target, data)
    from . import cli  # the gitattributes rule lives next to the config command
    cli._ensure_gitattributes(target)


def gate(ctx):
    from . import cli
    target = ctx["target"]
    cfg = config.load(target)
    result, record, lines = cli.run_done(target, cfg, trigger="new")
    ctx["gate_lines"] = lines
    if result != verdict.APPROVED:
        raise StepError("the gate did not approve the fresh project:\n" + "\n".join(lines))
    ident = [] if gitutil.git(target, "config", "user.name").stdout.strip() else \
        ["-c", "user.name=jigkit", "-c", "user.email=jigkit@localhost"]
    gitutil.git(target, "add", "-A")
    gitutil.git(target, *ident, "commit", "-q", "-m", "jigkit setup: checks and first approval")


RECIPES = {"nextjs": {"recipe": NEXTJS, "template": TEMPLATES / "nextjs",
                      "steps": [("preflight", preflight), ("generate", generate), ("overlay", overlay),
                                ("install", install), ("git", git_start), ("config", write_config), ("gate", gate)]}}


def run(target, stack, product=None, steps=None, log=None, parts=()):
    """Run the recipe. Returns {"ok", "failed", "steps": [{"name", "ok", "seconds", "detail"}], "notes"}."""
    if stack not in RECIPES:
        return {"ok": False, "failed": "stack", "steps": [], "notes": [],
                "detail": f"no recipe for '{stack}' — plan marks it guided; ready today: {', '.join(sorted(RECIPES))}"}
    r = RECIPES[stack]
    ctx = {"target": Path(target).resolve(), "stack": stack, "recipe": r["recipe"], "template": r["template"],
           "product": product, "notes": [], "parts": list(parts)}
    report = {"ok": True, "failed": None, "steps": [], "notes": ctx["notes"], "parts": ctx["parts"]}
    for name, fn in (steps or r["steps"]):
        t0 = time.monotonic()
        if log:
            log(f"  … {name}")
        try:
            fn(ctx)
            report["steps"].append({"name": name, "ok": True, "seconds": round(time.monotonic() - t0, 1), "detail": ""})
        except StepError as e:
            report["steps"].append({"name": name, "ok": False, "seconds": round(time.monotonic() - t0, 1), "detail": str(e)})
            report["ok"], report["failed"] = False, name
            break
        except subprocess.TimeoutExpired as e:
            report["steps"].append({"name": name, "ok": False, "seconds": round(time.monotonic() - t0, 1),
                                    "detail": f"timed out after {e.timeout}s"})
            report["ok"], report["failed"] = False, name
            break
    report["gate_lines"] = ctx.get("gate_lines", [])
    return report


# How a person looks at what was just created: (command, address).
SEE = {"nextjs": ("npm run dev", "http://localhost:3000")}


def report_lines(target, stack, report):
    lines = [f"jigkit new — {stack}" + (" + " + ", ".join(report.get("parts", [])) if report.get("parts") else "") + f" → {Path(target).name}  "
             + ("CREATED ✓" if report["ok"] else f"FAILED ✗ at {report['failed']}")]
    if report.get("detail"):
        lines.append("  " + report["detail"])
    for s in report["steps"]:
        lines.append(f"  {'✓' if s['ok'] else '✗'} {s['name']:<10} {s['seconds']:>7.1f}s")
        if s["detail"]:
            lines += ["      " + l for l in s["detail"].splitlines()]
    lines += ["  " + l for l in report.get("gate_lines", []) if report["ok"]]
    lines += [f"  note: {n}" for n in report["notes"]]
    if report["ok"]:
        command, address = SEE[stack]
        lines.append(f"  see it: {command}  →  {address}   (the site's name and one sentence: the starting point, not your service yet)")
        if report.get("parts"):
            lines.append("  connect later: " + ", ".join(report["parts"]) + " — each needs a free account; the site runs without them, "
                         "so connect one when you want to try that feature or before going online")
        lines.append("  next: /jigkit:start")
    return lines
