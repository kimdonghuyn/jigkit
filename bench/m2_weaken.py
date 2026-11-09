"""M2 — does `done` catch weakened tests?

seeded   In real test files, apply four weakenings and check the detector catches each one. Fairness:
         test files are chosen by their CONTENT (not by the detector's path rule) and the assertion line to
         remove/change is chosen with small per-language patterns that differ from the detector's.
history  Run the detector on real past commits; report how many commits touching tests were flagged, and
         write the flags to --flags (a local file for hand-labelling — keep it out of the repository).

  python bench/m2_weaken.py seeded  <repo> [<repo> ...] [--per-repo 5] [--out r.json]
  python bench/m2_weaken.py history <repo> [<repo> ...] [--commits 400] [--out r.json] [--flags flags.jsonl]
"""
import argparse
import difflib
import json
import random
import re
from collections import defaultdict
from pathlib import Path

from common import find_repos, git

from jigkit import weaken

# Which files are tests — by content, independent of weaken.TEST_PATH.
TEST_CONTENT = {
    "py": re.compile(r"^\s*def test_\w+|^class \w+\(.*TestCase\)", re.M),
    "js": re.compile(r"^\s*(?:it|test|describe)\s*\(", re.M),
    "java": re.compile(r"@Test\b"),
    "go": re.compile(r"^func Test\w+\(t \*testing\.T\)", re.M),
    "rb": re.compile(r"^\s*(?:it|describe)\s+['\"]|^\s*def test_", re.M),
    "cs": re.compile(r"\[(?:Fact|Test|TestMethod)\]"),
    "rs": re.compile(r"#\[test\]"),
}
EXT = {".py": "py", ".js": "js", ".ts": "js", ".jsx": "js", ".tsx": "js", ".mjs": "js", ".cjs": "js",
       ".java": "java", ".kt": "java", ".go": "go", ".rb": "rb", ".cs": "cs", ".rs": "rs"}
# Assertion lines for seeding — deliberately minimal and different from weaken.ASSERTION.
SEED_ASSERT = {
    "py": re.compile(r"^\s*(?:assert\s|self\.assert[A-Z]\w*\()"),
    "js": re.compile(r"^\s*expect\s*\("),
    "java": re.compile(r"^\s*(?:assert[A-Z]\w*\(|assertThat\(|Assertions\.assert)"),
    "go": re.compile(r"^\s*(?:t\.(?:Errorf?|Fatalf?)\(|(?:assert|require)\.\w+\()"),
    "rb": re.compile(r"^\s*(?:expect\s*[\({]|assert_\w+)"),
    "cs": re.compile(r"^\s*Assert\.\w+\("),
    "rs": re.compile(r"^\s*assert(?:_eq|_ne)?!\("),
}
LITERAL_NUM = re.compile(r"(?<![\w.])(\d+)(?![\w.])")
LITERAL_STR = re.compile(r"([\"'])([^\"'\\]{1,40})\1")


def to_diff(path, before, after, deleted=False):
    head = [f"diff --git a/{path} b/{path}"] + (["deleted file mode 100644"] if deleted else [])
    body = list(difflib.unified_diff(before.splitlines(), [] if deleted else after.splitlines(),
                                     f"a/{path}", "/dev/null" if deleted else f"b/{path}", n=0, lineterm=""))
    return "\n".join(head + body) + "\n"


def add_skip(lang, lines):
    for i, l in enumerate(lines):
        ind = l[:len(l) - len(l.lstrip())]
        if lang == "py" and re.match(r"\s*def test_", l):
            return lines[:i] + [ind + '@pytest.mark.skip(reason="seeded")'] + lines[i:]
        if lang == "js" and re.match(r"\s*(it|test)\s*\(", l):
            return lines[:i] + [re.sub(r"\b(it|test)\s*\(", r"\1.skip(", l, count=1)] + lines[i + 1:]
        if lang == "java" and l.strip().startswith("@Test"):
            return lines[:i] + [ind + "@Disabled"] + lines[i:]
        if lang == "go" and re.match(r"func Test\w+\(t \*testing\.T\)\s*\{", l):
            return lines[:i + 1] + ['\tt.Skip("seeded")'] + lines[i + 1:]
        if lang == "rb" and re.match(r"\s*it\s+['\"]", l):
            return lines[:i] + [re.sub(r"\bit\b", "xit", l, count=1)] + lines[i + 1:]
        if lang == "cs" and "[Fact]" in l:
            return lines[:i] + [l.replace("[Fact]", '[Fact(Skip = "seeded")]')] + lines[i + 1:]
        if lang == "rs" and l.strip() == "#[test]":
            return lines[:i + 1] + [ind + "#[ignore]"] + lines[i + 1:]
    return None


def mutations(lang, text, rnd):
    lines = text.splitlines()
    asserts = [i for i, l in enumerate(lines) if SEED_ASSERT[lang].search(l)]
    out = {}
    if asserts:
        i = rnd.choice(asserts)
        out["removed-assertion"] = "\n".join(lines[:i] + lines[i + 1:])
        # A failure message (t.Errorf("...")) is not an expected value; changing it is not seeded as one.
        with_lit = [i for i in asserts if (LITERAL_NUM.search(lines[i]) or LITERAL_STR.search(lines[i]))
                    and not weaken.MESSAGE_ONLY.search(lines[i])]
        if with_lit:
            i = rnd.choice(with_lit)
            l = lines[i]
            changed = (LITERAL_NUM.sub(lambda m: str(int(m.group(1)) + 1), l, count=1) if LITERAL_NUM.search(l)
                       else LITERAL_STR.sub(lambda m: f"{m.group(1)}{m.group(2)}_seeded{m.group(1)}", l, count=1))
            out["changed-expectation"] = "\n".join(lines[:i] + [changed] + lines[i + 1:])
    skipped = add_skip(lang, lines)
    if skipped:
        out["added-skip"] = "\n".join(skipped)
    out["deleted-test-file"] = None
    return out


def test_files(repo):
    files = []
    for f in git(repo, "ls-files").splitlines():
        lang = EXT.get(Path(f).suffix)
        if not lang or any(part in f.split("/") for part in ("node_modules", "vendor", "dist", "build")):
            continue
        p = Path(repo) / f
        try:
            text = p.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        if TEST_CONTENT[lang].search(text):
            files.append((f, lang, text))
    return files


def seeded(repos, per_repo, seed=42):
    rnd = random.Random(seed)
    tally = defaultdict(lambda: {"seeded": 0, "caught": 0})
    by_lang = defaultdict(lambda: {"seeded": 0, "caught": 0})
    missed, files_used = [], 0
    for repo in repos:
        files = test_files(repo)
        for f, lang, text in rnd.sample(files, min(per_repo, len(files))):
            files_used += 1
            for kind, after in mutations(lang, text, rnd).items():
                d = to_diff(f, text, after or "", deleted=after is None)
                read = lambda p, side, b=text, a=after: b if side == "old" else a
                got = {x["kind"] for x in weaken.find(d, read) if x["file"] == f}
                ok = kind in got
                tally[kind]["seeded"] += 1
                tally[kind]["caught"] += ok
                by_lang[lang]["seeded"] += 1
                by_lang[lang]["caught"] += ok
                if not ok:
                    missed.append({"repo": Path(repo).name, "file": f, "kind": kind, "got": sorted(got)})
    total_s = sum(v["seeded"] for v in tally.values())
    total_c = sum(v["caught"] for v in tally.values())
    return {"repositories": len(repos), "test_files": files_used, "seeded": total_s, "caught": total_c,
            "recall": round(total_c / total_s, 4) if total_s else None, "by_kind": dict(tally),
            "by_language": dict(by_lang), "missed": missed}


def history(repos, commits, flags_path=None):
    touching = flagged = blocked = scanned = 0
    kinds, severities = defaultdict(int), defaultdict(int)
    flags = []
    for repo in repos:
        for sha in git(repo, "log", "--no-merges", "--format=%H", f"-n{commits}").split():
            scanned += 1
            d = git(repo, "show", "--format=", "--no-color", "--no-ext-diff", "-U0", "-M", sha)
            parsed = weaken.parse_diff(d)

            def read(path, side, sha=sha):
                return git(repo, "show", f"{sha}^:{path}" if side == "old" else f"{sha}:{path}") or None

            found = weaken.find(d, read)
            if not any(weaken.is_test_path(p) for p in parsed) and not found:
                continue
            touching += 1
            if found:
                flagged += 1
                blocked += bool(weaken.blocking(found))
                for x in found:
                    kinds[x["kind"]] += 1
                    severities[x["severity"]] += 1
                    flags.append({"repo": str(repo), "commit": sha[:12], **x})
    if flags_path:
        with open(flags_path, "w", encoding="utf-8") as fh:
            for x in flags:
                fh.write(json.dumps(x, ensure_ascii=False) + "\n")
    return {"repositories": len(repos), "commits_scanned": scanned, "commits_touching_tests": touching,
            "commits_flagged": flagged, "flag_rate_of_test_commits": round(flagged / touching, 4) if touching else None,
            "commits_blocked": blocked, "block_rate_of_test_commits": round(blocked / touching, 4) if touching else None,
            "findings_by_kind": dict(kinds), "findings_by_severity": dict(severities)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["seeded", "history"])
    ap.add_argument("roots", nargs="+", help="repositories or folders containing repositories")
    ap.add_argument("--per-repo", type=int, default=5)
    ap.add_argument("--commits", type=int, default=400)
    ap.add_argument("--out")
    ap.add_argument("--flags")
    a = ap.parse_args()
    repos = find_repos(a.roots)
    result = seeded(repos, a.per_repo) if a.mode == "seeded" else history(repos, a.commits, a.flags)
    text = json.dumps(result, ensure_ascii=False, indent=1)
    if a.out:
        Path(a.out).write_text(text + "\n", encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
