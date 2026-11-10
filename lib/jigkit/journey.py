"""User journeys: the steps a person walks through the product, and when each piece of data is needed.

One journey per file, `journeys/<id>.md`:

    # First purchase
    Who: ...
    Goal: ...

    ## Steps
    | step | screen | the user | done when |
    | browse | / | looks at products | opens a product |

    ## Data
    | step | data | when | why |
    | browse | product list | cached | changes a few times a day |

`screen` is a route (`/products/[id]`, resolved against a Next.js `app/` folder), a file path, or `-`
for a step without a screen. `when` is one of WHEN; anything but `now` needs a reason, because the
simplest way to serve data is to fetch it when asked.

What `check` verifies, all by reading files:
  - the tables are well formed and every data row belongs to a step
  - every screen exists
  - every step has a funnel event `<journey>.<step>` written literally in app code (so drop-off can be
    counted) and in a test (so a test walks the journey)
  - journeys with screens have a browser test check (`e2e`) configured, so that test actually runs
"""
import re
import subprocess
from pathlib import Path

from . import weaken

FOLDER = "journeys"
WHEN = {
    "now": "fetched when the user asks",
    "cached": "same answer for many users, refreshed now and then",
    "live": "the server pushes changes while the user watches",
    "later": "done in the background after the user moves on",
    "batch": "collected and processed on a schedule",
}
# The simplest pattern per stack for each timing. Shown next to each data row; blueprints build on it.
PATTERNS = {
    # Next.js 16 with Cache Components (the create-next-app default): segment configs such as
    # `revalidate` and `dynamic` are rejected by the build.
    "nextjs": {"now": "async component in <Suspense> (await connection() for sync data); Server Action to change it",
               "cached": "'use cache' + cacheLife()", "live": "Route Handler streaming SSE",
               "later": "after() from next/server; a queue + worker when it must survive a restart",
               "batch": "scheduled job (cron) calling a Route Handler"},
    "nextjs-classic": {"now": "dynamic rendering (cookies/headers, or dynamic = 'force-dynamic')",
                       "cached": "fetch revalidate / export const revalidate", "live": "Route Handler streaming SSE",
                       "later": "after() from next/server; a queue + worker when it must survive a restart",
                       "batch": "scheduled job (cron) calling a Route Handler"},
    "python": {"now": "endpoint", "cached": "endpoint + Cache-Control / in-process cache",
               "live": "SSE (StreamingResponse) or WebSocket", "later": "BackgroundTasks, a queue when it must survive restarts",
               "batch": "scheduled job (cron)"},
    "spring": {"now": "@RestController", "cached": "@Cacheable", "live": "SseEmitter or WebSocket",
               "later": "@Async, a queue when it must survive restarts", "batch": "@Scheduled"},
    "node": {"now": "fetch on demand", "cached": "HTTP cache / local cache", "live": "WebSocket or SSE client",
             "later": "background job on the server", "batch": "scheduled job"},
}
STEP_ID = re.compile(r"^[a-z0-9][a-z0-9-]*$")
PAGE = re.compile(r"^page\.(?:tsx|ts|jsx|js|mdx)$")
SOURCE_EXT = {".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs", ".vue", ".svelte", ".astro", ".py", ".java", ".kt",
              ".go", ".rs", ".rb", ".cs", ".swift", ".html"}
E2E_CHECKS = ("e2e",)


def _cells(line):
    return [c.strip() for c in line.strip().strip("|").split("|")]


def _table(lines):
    """Rows of the first markdown table in `lines`, as dicts keyed by lower-cased header."""
    rows = [l for l in lines if l.strip().startswith("|")]
    if len(rows) < 2:
        return []
    head = [h.lower() for h in _cells(rows[0])]
    out = []
    for r in rows[1:]:
        cells = _cells(r)
        if all(set(c) <= set("-: ") for c in cells):
            continue
        out.append(dict(zip(head, cells + [""] * (len(head) - len(cells)))))
    return out


def parse(path):
    path = Path(path)
    return parse_text(path.read_text(encoding="utf-8"), path.stem, path.as_posix())


def parse_text(text, stem, file=None):
    sections, current = {}, None
    title = stem
    for line in text.splitlines():
        if line.startswith("# "):
            title = line[2:].strip()
        elif line.startswith("## "):
            current = line[3:].strip().lower()
            sections[current] = []
        elif current:
            sections[current].append(line)
    steps = [{"id": r.get("step", ""), "screen": r.get("screen", ""), "user": r.get("the user", ""),
              "done_when": r.get("done when", "")} for r in _table(sections.get("steps", []))]
    data = [{"step": r.get("step", ""), "data": r.get("data", ""), "when": r.get("when", "").lower(),
             "why": r.get("why", "")} for r in _table(sections.get("data", []))]
    return {"id": stem, "file": file or f"{FOLDER}/{stem}.md", "title": title, "steps": steps, "data": data}


JOURNEY_PATH = re.compile(rf"^{FOLDER}/([^/]+)\.md$")


def weakened(diff, read):
    """Steps removed from a journey, found like weakened tests: they block until a human gives a reason.

    Deleting a step (or the whole journey) makes `check` pass without the app doing what the
    journey promised — the same shortcut as deleting a failing test."""
    out = []
    for path, f in weaken.parse_diff(diff).items():
        old_path = f["from"]
        m = JOURNEY_PATH.match(old_path)
        if not m:
            continue
        old = read(old_path, "old")
        if old is None:
            continue
        new = None if f["deleted"] or not JOURNEY_PATH.match(path) else read(path, "new")
        before = [s["id"] for s in parse_text(old, m.group(1))["steps"]]
        after = {s["id"] for s in parse_text(new, m.group(1))["steps"]} if new is not None else set()
        for step in (s for s in before if s not in after):
            out.append({"file": old_path, "kind": "removed-journey-step", "severity": "block",
                        "detail": f"step '{step}' was removed from the journey"})
    return out


def load(root):
    folder = Path(root) / FOLDER
    return [parse(p) for p in sorted(folder.glob("*.md"))] if folder.is_dir() else []


def _tracked(root):
    r = subprocess.run(["git", "ls-files", "-co", "--exclude-standard"], cwd=str(root), capture_output=True,
                       text=True, encoding="utf-8", errors="replace")
    skip = (f"{FOLDER}/", "references/")  # the journeys themselves and the references board are not app code
    return [l for l in r.stdout.splitlines()
            if l and Path(l).suffix.lower() in SOURCE_EXT and not l.startswith(skip)]


def _routes(root, files):
    """Next.js App Router routes → page file. Route groups `(x)` and parallel slots `@x` add no segment."""
    out = {}
    for f in files:
        parts = f.split("/")
        if not PAGE.match(parts[-1]) or "app" not in parts[:-1]:
            continue
        i = len(parts) - 2 - parts[:-1][::-1].index("app")  # the nearest `app` folder above the page
        segs = [s for s in parts[i + 1:-1] if not (s.startswith("(") and s.endswith(")")) and not s.startswith("@")]
        out.setdefault("/" + "/".join(segs), f)
    return out


def _screen_exists(root, screen, routes):
    if screen.startswith("/") and "." not in screen.rsplit("/", 1)[-1]:
        return (screen.rstrip("/") or "/") in routes
    return (Path(root) / screen).is_file()


def check(root, configured_checks):
    """Problems (strings) across all journeys. An empty list means every journey is consistent."""
    root = Path(root)
    journeys = load(root)
    if not journeys:
        return journeys, []
    files = _tracked(root)
    routes = _routes(root, files)
    texts = {}
    for f in files:
        try:
            texts[f] = (root / f).read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
    tests = {f: t for f, t in texts.items() if weaken.is_test_path(f)}
    app = {f: t for f, t in texts.items() if f not in tests}
    problems, has_screens = [], False
    for j in journeys:
        where = f"{FOLDER}/{j['id']}.md"
        if not j["steps"]:
            problems.append(f"{where}: no '## Steps' table")
        ids = [s["id"] for s in j["steps"]]
        for s in j["steps"]:
            if not STEP_ID.match(s["id"]):
                problems.append(f"{where}: step '{s['id']}' — use lower-case letters, digits and '-'")
            if ids.count(s["id"]) > 1:
                problems.append(f"{where}: step '{s['id']}' appears twice")
            if s["screen"] and s["screen"] != "-":
                has_screens = True
                if not _screen_exists(root, s["screen"], routes):
                    problems.append(f"{where}: step '{s['id']}' — screen {s['screen']} not found"
                                    + (" (no app/ page for this route)" if s["screen"].startswith("/") else ""))
            event = f"{j['id']}.{s['id']}"
            if not any(event in t for t in app.values()):
                problems.append(f"{where}: funnel event '{event}' is not recorded anywhere in the app — "
                                f"write it literally where this step happens")
            if not any(event in t for t in tests.values()):
                problems.append(f"{where}: no test walks step '{s['id']}' — a journey test must mention '{event}'")
        for d in j["data"]:
            if d["step"] not in ids:
                problems.append(f"{where}: data '{d['data']}' belongs to unknown step '{d['step']}'")
            if d["when"] not in WHEN:
                problems.append(f"{where}: data '{d['data']}' — when '{d['when']}' must be one of {', '.join(WHEN)}")
            elif d["when"] != "now" and not d["why"]:
                problems.append(f"{where}: data '{d['data']}' is '{d['when']}' — say why fetching it when asked ('now') "
                                f"is not enough")
    if has_screens and not any(c["name"].split(":")[0] in E2E_CHECKS for c in configured_checks):
        problems.append("journeys have screens but no browser test check is configured — "
                        "run `jk config write-detected --include e2e`")
    return journeys, problems


CACHE_COMPONENTS = re.compile(r"cacheComponents\s*:\s*true")


def pattern_stack(stacks, root=None):
    for name, keys in (("nextjs", {"nextjs"}), ("spring", {"gradle", "maven"}), ("python", {"python"}), ("node", {"node"})):
        if keys & set(stacks):
            if name == "nextjs" and root is not None:
                configs = list(Path(root).glob("next.config.*")) + list(Path(root).glob("*/next.config.*"))
                on = any(CACHE_COMPONENTS.search(p.read_text(encoding="utf-8", errors="replace")) for p in configs)
                return "nextjs" if on else "nextjs-classic"
            return name
    return None
