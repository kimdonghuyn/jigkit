"""`.jigkit/config.json` — committed to the repository so everyone runs the same checks.

Commands may contain placeholders that are resolved on the machine that runs them, because a
committed config is shared between macOS, Linux and Windows:
  {python}   the interpreter running jigkit (python3 on macOS, python on Windows)
  {gradlew}  ./gradlew  or  gradlew.bat
  {mvnw}     ./mvnw     or  mvnw.cmd
"""
import json
import os
import shlex
import sys
from pathlib import Path

CONFIG_REL = Path(".jigkit") / "config.json"
HISTORY_REL = Path(".jigkit") / "history.jsonl"
DEFAULT_TIMEOUT = 900  # seconds per check; a full test suite on a laptop rarely needs more


def path(root):
    return Path(root) / CONFIG_REL


def load(root):
    p = path(root)
    if not p.exists():
        return None
    data = json.loads(p.read_text(encoding="utf-8"))
    if not isinstance(data.get("checks"), list):
        raise ValueError(f"{CONFIG_REL}: 'checks' must be a list")
    for c in data["checks"]:
        if not c.get("name") or not c.get("run"):
            raise ValueError(f"{CONFIG_REL}: every check needs 'name' and 'run': {c}")
    return data


def save(root, data):
    p = path(root)
    p.parent.mkdir(parents=True, exist_ok=True)
    data = {"version": 1, **{k: v for k, v in data.items() if k != "version"}}
    with p.open("w", encoding="utf-8", newline="\n") as f:  # LF everywhere: the file is shared across OSes
        f.write(json.dumps(data, ensure_ascii=False, indent=2) + "\n")
    return p


def resolve(command):
    """Replace placeholders for this machine."""
    windows = os.name == "nt"
    python = sys.executable or ("python" if windows else "python3")
    python = f'"{python}"' if windows else shlex.quote(python)
    return (command.replace("{python}", python)
            .replace("{gradlew}", "gradlew.bat" if windows else "./gradlew")
            .replace("{mvnw}", "mvnw.cmd" if windows else "./mvnw"))
