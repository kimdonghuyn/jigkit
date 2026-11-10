"""Small git helpers. Every call is read-only."""
import hashlib
import subprocess
from pathlib import Path


def git(cwd, *args):
    """Run git and return CompletedProcess with text output (never raises on a non-zero exit)."""
    return subprocess.run(["git", *args], cwd=str(cwd), capture_output=True, text=True,
                          encoding="utf-8", errors="replace")


def repo_root(cwd="."):
    r = git(cwd, "rev-parse", "--show-toplevel")
    return Path(r.stdout.strip()) if r.returncode == 0 and r.stdout.strip() else None


def ref_exists(cwd, ref):
    return git(cwd, "rev-parse", "--verify", "--quiet", ref + "^{commit}").returncode == 0


def head(cwd):
    r = git(cwd, "rev-parse", "--short", "HEAD")
    return r.stdout.strip() if r.returncode == 0 else None


def comparison_base(cwd, explicit=None):
    """The commit that "the current change" is measured against.

    Order: an explicit ref; the merge-base with this branch's upstream; the merge-base with the
    remote default branch; otherwise HEAD (only uncommitted work counts)."""
    if explicit:
        if not ref_exists(cwd, explicit):
            raise ValueError(f"base ref not found: {explicit}")
        return explicit
    candidates = ["@{upstream}"]
    default = git(cwd, "symbolic-ref", "--quiet", "--short", "refs/remotes/origin/HEAD").stdout.strip()
    if default:
        candidates.append(default)
    candidates += ["origin/main", "origin/master"]
    for ref in candidates:
        if ref_exists(cwd, ref):
            mb = git(cwd, "merge-base", "HEAD", ref).stdout.strip()
            if mb:
                return mb
    return "HEAD" if ref_exists(cwd, "HEAD") else None


def change_diff(cwd, base, exclude=()):
    """Unified diff (no context) of everything since `base`, including uncommitted edits,
    plus the list of untracked files (they are new files the diff cannot show).
    `exclude` folders (such as `.jigkit`, whose history grows with every run) are left out."""
    spec = ["--", "."] + [f":(exclude){e}" for e in exclude] if exclude else []
    if base:
        diff = git(cwd, "diff", "--no-color", "--no-ext-diff", "-U0", "-M", base, *spec).stdout
    else:  # a repository with no commits yet
        diff = ""
    untracked = [l for l in git(cwd, "ls-files", "--others", "--exclude-standard", *spec).stdout.splitlines() if l]
    return diff, untracked


def changed_paths(diff, untracked):
    """Every path the change touches: from the diff headers plus untracked files."""
    paths = {l.split(" b/", 1)[-1] for l in diff.splitlines() if l.startswith("diff --git ")}
    return sorted(paths | set(untracked))


def change_id(cwd, base, exclude=(".jigkit",)):
    """A fingerprint of the change *as content*: the same edits give the same id whether they are
    still uncommitted or were just committed, so an approval survives the commit that follows it.
    None when nothing changed."""
    diff, untracked = change_diff(cwd, base, exclude)
    paths = changed_paths(diff, untracked)
    if not paths:
        return None
    h = hashlib.sha256()
    for p in paths:
        f = Path(cwd) / p
        body = f.read_bytes() if f.is_file() else b"<deleted>"
        h.update(f"{p}\0{len(body)}\0".encode("utf-8"))
        h.update(body)
    return h.hexdigest()


def remote_host(cwd):
    url = git(cwd, "remote", "get-url", "origin").stdout.strip().lower()
    for host in ("github.com", "gitlab"):
        if host in url:
            return host.split(".")[0]
    return "other" if url else "none"
