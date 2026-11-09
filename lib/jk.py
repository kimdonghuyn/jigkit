"""Entry point for the jigkit skills: python3 "${CLAUDE_PLUGIN_ROOT}/lib/jk.py" <command> ...
Python puts this file's folder on sys.path, so the `jigkit` package next to it is importable."""
import sys

from jigkit.cli import main

if __name__ == "__main__":
    sys.exit(main())
