"""Propose checks (test / build / lint / typecheck) by reading manifest files only.

Every proposal carries `why` — the file that led to it — so the user can confirm instead of trust.
The repository root is scanned, plus one level of sub-folders (a frontend/ and backend/ in one repo).
Nothing here runs a command.
"""
import json
import re
from pathlib import Path

SKIP_DIRS = {".git", "node_modules", ".venv", "venv", "build", "dist", "target", "out", ".next", ".idea",
             ".gradle", "vendor", "__pycache__", ".jigkit"}
NPM_PLACEHOLDER = "no test specified"
# A sub-folder counts as its own project only if it has one of these — otherwise tests/ or docs/
# would be mistaken for projects.
MANIFESTS = ("package.json", "pyproject.toml", "setup.py", "setup.cfg", "requirements.txt", "go.mod", "Cargo.toml",
             "build.gradle", "build.gradle.kts", "gradlew", "pom.xml", "deno.json", "deno.jsonc", "Gemfile", "Makefile")


def _read(p):
    try:
        return p.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return ""


def _check(name, run, cwd, why):
    c = {"name": name, "run": run, "why": why}
    if cwd and cwd != ".":
        c["cwd"] = cwd
    return c


TEST_SCRIPTS = ("test", "test:unit", "test:ci", "vitest", "jest")  # the first one present becomes "test"
# A script named "test" is not always a test: one popular template's "test" runs a formatter. Count it as a
# test only if it reaches a test runner (following "pnpm other-script" one hop at a time).
TEST_RUNNER = re.compile(
    r"\b(?:vitest|jest|mocha|ava|tape?|playwright|cypress|karma|jasmine|uvu|c8|nyc|pytest|rspec|deno test|bun test"
    r"|go test|cargo test|dotnet test|ng test|react-scripts test|vue-cli-service test|node --test|tsx --test"
    r"|turbo(?: run)? test|nx (?:run-many .*-t |affected .*-t )?test|lerna run test|run-[sp] .*test|npm-run-all .*test)\b"
    r"|\btests?/|run[-_]?tests?\b|\.test\.[cm]?[jt]s\b|\bspec/")
SCRIPT_CALL = re.compile(r"^(?:npm run|pnpm(?: run)?|yarn(?: run)?|bun run)\s+([\w:.-]+)")


def _runs_tests(command, scripts, depth=0):
    if TEST_RUNNER.search(command):
        return True
    m = SCRIPT_CALL.match(command.strip())
    if m and depth < 3 and m.group(1) in scripts:
        return _runs_tests(scripts[m.group(1)], scripts, depth + 1)
    return False
E2E_SCRIPTS = ("test:e2e", "e2e", "test:playwright", "playwright")  # browser tests: proposed, not enabled by default


def _node(d, rel):
    pkg = d / "package.json"
    if not pkg.exists():
        return [], []
    try:
        data = json.loads(_read(pkg) or "{}")
    except ValueError:
        return [], ["node"]
    scripts = data.get("scripts", {}) or {}
    deps = {**(data.get("dependencies") or {}), **(data.get("devDependencies") or {})}
    stacks = ["node"] + (["nextjs"] if "next" in deps else [])
    if (d / "pnpm-lock.yaml").exists():
        pm, run, test = "pnpm", "pnpm {}", "pnpm test"
    elif (d / "yarn.lock").exists():
        pm, run, test = "yarn", "yarn {}", "yarn test"
    elif (d / "bun.lockb").exists() or (d / "bun.lock").exists():
        pm, run, test = "bun", "bun run {}", "bun run test"
    else:
        pm, run, test = "npm", "npm run {}", "npm test"
    out, where = [], f"{rel}/package.json".lstrip("./")
    for script in TEST_SCRIPTS:
        if script in scripts and NPM_PLACEHOLDER not in scripts[script]:
            command = test if script == "test" else run.format(script)
            if _runs_tests(scripts[script], scripts):
                out.append(_check("test", command, rel, f"{where} scripts.{script} ({pm})"))
            else:  # keep it as a check, but do not let it pass for a test
                out.append(_check("test-script", command, rel,
                                  f"{where} scripts.{script} runs `{scripts[script][:40]}` — no test runner found"))
            break
    for script, name in (("typecheck", "typecheck"), ("type-check", "typecheck"), ("lint", "lint"), ("build", "build")):
        if script in scripts and not any(c["name"] == name for c in out):
            out.append(_check(name, run.format(script), rel, f"{where} scripts.{script}"))
    e2e = next((s for s in E2E_SCRIPTS if s in scripts), None)
    if e2e:
        out.append({**_check("e2e", run.format(e2e), rel, f"{where} scripts.{e2e} — needs a browser, slower"), "optional": True})
    elif "@playwright/test" in deps or list(d.glob("playwright.config.*")):
        npx = {"pnpm": "pnpm exec", "yarn": "yarn", "bun": "bunx"}.get(pm, "npx")
        out.append({**_check("e2e", f"{npx} playwright test", rel, "Playwright is set up — needs a browser, slower"), "optional": True})
    return out, stacks


def _python(d, rel):
    manifests = [d / n for n in ("pyproject.toml", "setup.cfg", "setup.py", "tox.ini", "requirements.txt",
                                 "requirements-dev.txt", "requirements_dev.txt")]
    present = [m for m in manifests if m.exists()]
    test_files = list(d.glob("tests/test_*.py")) + list(d.glob("test/test_*.py")) + list(d.glob("test_*.py"))
    if not present and not test_files:
        return [], []
    text = " ".join(_read(m) for m in present).lower()
    out = []
    if "pytest" in text or (d / "conftest.py").exists() or (d / "tests" / "conftest.py").exists():
        why = next((m.name for m in present if "pytest" in _read(m).lower()), "conftest.py")
        out.append(_check("test", "{python} -m pytest", rel, f"{rel}/{why} mentions pytest".lstrip("./")))
    elif test_files:
        folder = test_files[0].parent.relative_to(d).as_posix()
        start = folder if folder != "." else "."
        out.append(_check("test", f"{{python}} -m unittest discover -s {start}", rel,
                          f"{test_files[0].relative_to(d).as_posix()} (unittest)"))
    # run as modules of the project's interpreter: tools installed in .venv are not on PATH
    if "ruff" in text:
        out.append(_check("lint", "{python} -m ruff check .", rel, "ruff is a dependency"))
    if re.search(r"\bmypy\b", text):
        out.append(_check("typecheck", "{python} -m mypy .", rel, "mypy is a dependency"))
    return out, ["python"]


def _simple(d, rel, skip=()):
    out, stacks = [], []
    if (d / "go.mod").exists():
        stacks.append("go")
        out += [_check("test", "go test ./...", rel, "go.mod"), _check("build", "go build ./...", rel, "go.mod"),
                _check("lint", "go vet ./...", rel, "go.mod")]
    if (d / "Cargo.toml").exists():
        stacks.append("rust")
        out += [_check("test", "cargo test", rel, "Cargo.toml"), _check("build", "cargo build", rel, "Cargo.toml")]
    if "gradle" in skip:
        pass
    elif (d / "gradlew").exists() or (d / "gradlew.bat").exists():
        stacks.append("gradle")
        out += [_check("test", "{gradlew} test", rel, "gradlew"), _check("build", "{gradlew} assemble", rel, "gradlew")]
    elif (d / "build.gradle").exists() or (d / "build.gradle.kts").exists():
        stacks.append("gradle")
        out += [_check("test", "gradle test", rel, "build.gradle (no wrapper)")]
    if (d / "pom.xml").exists() and "maven" not in skip:
        stacks.append("maven")
        mvn = "{mvnw}" if (d / "mvnw").exists() or (d / "mvnw.cmd").exists() else "mvn"
        out += [_check("test", f"{mvn} -q test", rel, "pom.xml")]
    if list(d.glob("*.sln")) or list(d.glob("*.csproj")):
        stacks.append("dotnet")
        out += [_check("test", "dotnet test", rel, "*.sln / *.csproj"), _check("build", "dotnet build", rel, "*.sln / *.csproj")]
    if (d / "deno.json").exists() or (d / "deno.jsonc").exists():
        stacks.append("deno")
        out += [_check("test", "deno test", rel, "deno.json"), _check("lint", "deno lint", rel, "deno.json")]
    if (d / "Gemfile").exists():
        stacks.append("ruby")
        if (d / "spec").is_dir():
            out.append(_check("test", "bundle exec rspec", rel, "Gemfile + spec/"))
        elif (d / "Rakefile").exists():
            out.append(_check("test", "bundle exec rake test", rel, "Gemfile + Rakefile"))
    mk = d / "Makefile"
    if mk.exists():
        targets = set(re.findall(r"^([A-Za-z][\w-]*)\s*:(?!=)", _read(mk), re.M))
        for t in ("test", "lint", "build"):
            if t in targets and not any(c["name"] == t for c in out):
                out.append(_check(t, f"make {t}", rel, f"Makefile target '{t}'"))
        if targets & {"test", "lint", "build"}:
            stacks.append("make")
    return out, stacks


def _deploy(root):
    if (root / "vercel.json").exists() or (root / ".vercel").is_dir():
        return "vercel"
    for name, label in (("netlify.toml", "netlify"), ("fly.toml", "fly"), ("render.yaml", "render"),
                        ("app.yaml", "gcp-app-engine"), ("Procfile", "heroku-like")):
        if (root / name).exists():
            return label
    wf = root / ".github" / "workflows"
    if wf.is_dir() and any("deploy" in p.name.lower() or "deploy" in _read(p).lower() for p in wf.glob("*.y*ml")):
        return "github-actions"
    if (root / "Dockerfile").exists():
        return "docker"
    return "unknown"


def detect(root):
    root = Path(root)
    folders = [(root, ".")]
    for sub in sorted(p for p in root.iterdir() if p.is_dir() and p.name not in SKIP_DIRS and not p.name.startswith(".")):
        if any((sub / m).exists() for m in MANIFESTS) or list(sub.glob("*.sln")) or list(sub.glob("*.csproj")):
            folders.append((sub, sub.name))
    # A root build that already covers its modules (Maven aggregator, Gradle multi-project, a Node
    # workspace) must not be repeated per module.
    covered = set()
    if (root / "pom.xml").exists():
        covered.add("maven")
    if any((root / n).exists() for n in ("settings.gradle", "settings.gradle.kts", "gradlew", "build.gradle", "build.gradle.kts")):
        covered.add("gradle")
    root_pkg = _read(root / "package.json")
    if (root / "pnpm-workspace.yaml").exists() or '"workspaces"' in root_pkg:
        covered.add("node")
    checks, stacks = [], []
    for d, rel in folders:
        sub = rel != "."
        runners = [lambda d, rel: _simple(d, rel, covered if sub else ())]
        if not (sub and "node" in covered):
            runners.insert(0, _node)
        runners.insert(1, _python)
        for fn in runners:
            c, s = fn(d, rel)
            for x in c:  # first proposal wins for the same check in the same folder (e.g. Gradle before Maven)
                if (x["name"], x.get("cwd", ".")) not in {(y["name"], y.get("cwd", ".")) for y in checks}:
                    checks.append(x)
            stacks += s
    # Two "test" checks (root and frontend/) must stay distinguishable: sub-folder ones become "test:frontend".
    names = [c["name"] for c in checks]
    for c in checks:
        if c.get("cwd") and names.count(c["name"]) > 1:
            c["name"] = f"{c['name']}:{c['cwd']}"
    required = [c for c in checks if not c.get("optional")]
    optional = [{k: v for k, v in c.items() if k != "optional"} for c in checks if c.get("optional")]
    return {"checks": required, "optional": optional, "stacks": sorted(set(stacks)), "deploy": _deploy(root),
            "warnings": _warnings([d for d, _ in folders], required, root)}


ENV_TEMPLATES = (".env.example", ".env.sample", ".env.template", ".env.local.example")
ENV_FILES = (".env", ".env.local", ".env.development", ".env.development.local")


def _warnings(folders, required, root):
    out = []
    for d in folders:
        template = next((t for t in ENV_TEMPLATES if (d / t).exists()), None)
        if template and not any((d / f).exists() for f in ENV_FILES):
            where = d.relative_to(root).as_posix()
            prefix = "" if where == "." else f"{where}/"
            out.append(f"{prefix}{template} exists but no {prefix}.env / .env.local — a build that needs these "
                       f"variables will fail for configuration, not code")
    if required and not any(c["name"].split(":")[0] == "test" for c in required):
        out.append("no test check found — an approval would only mean it builds and lints, not that it works")
    return out
