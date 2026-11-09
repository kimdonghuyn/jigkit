"""M1 — does detect find the checks? Runs `detect` (reads manifests only) on every git repository under the
given folders and prints aggregate numbers. With --names, per-repository rows are included (use it only for
public repositories).

  python bench/m1_detect.py <folder> [<folder> ...] [--names] [--out result.json]
"""
import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path

from common import find_repos, git

from jigkit import detect

CODE_EXT = {".py", ".js", ".ts", ".tsx", ".jsx", ".mjs", ".java", ".kt", ".go", ".rs", ".rb", ".cs", ".php", ".swift", ".scala"}


def has_code(repo):
    return any(Path(f).suffix in CODE_EXT for f in git(repo, "ls-files").splitlines()[:5000])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("roots", nargs="+")
    ap.add_argument("--names", action="store_true")
    ap.add_argument("--out")
    a = ap.parse_args()
    rows = []
    for repo in find_repos(a.roots):
        found = detect.detect(repo)
        kinds = {c["name"].split(":")[0] for c in found["checks"]}
        rows.append({"repo": repo.name, "code": has_code(repo), "stacks": found["stacks"], "kinds": sorted(kinds),
                     "deploy": found["deploy"], "commands": [c["run"] for c in found["checks"]]})
    code = [r for r in rows if r["code"]]
    by_stack = defaultdict(lambda: {"repos": 0, "with_test": 0})
    for r in code:
        for s in r["stacks"] or ["(none detected)"]:
            by_stack[s]["repos"] += 1
            by_stack[s]["with_test"] += "test" in r["kinds"]
    result = {
        "repositories": len(rows),
        "code_repositories": len(code),
        "with_any_check": sum(1 for r in code if r["kinds"]),
        "with_test": sum(1 for r in code if "test" in r["kinds"]),
        "with_build": sum(1 for r in code if "build" in r["kinds"]),
        "with_lint_or_typecheck": sum(1 for r in code if {"lint", "typecheck"} & set(r["kinds"])),
        "by_stack": dict(sorted(by_stack.items())),
        "deploy": dict(Counter(r["deploy"] for r in code)),
        "no_check_code_repos": sum(1 for r in code if not r["kinds"]),
    }
    if a.names:
        result["rows"] = rows
    text = json.dumps(result, ensure_ascii=False, indent=1)
    if a.out:
        Path(a.out).write_text(text + "\n", encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
