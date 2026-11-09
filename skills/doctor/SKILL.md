---
name: doctor
description: Checks that this machine and project are ready for jigkit — Python 3.9+, git, GitHub CLI login, the claude CLI, whether the installed jigkit is the latest version, and whether the project has a jigkit config. Use for "/jigkit:doctor", "is jigkit set up?", "check jigkit", or when a jigkit command fails unexpectedly.
---

# doctor

Run (use `python` if `python3` is not found):

```
python3 "${CLAUDE_PLUGIN_ROOT}/lib/jk.py" doctor
```

Show the result as printed (✓ ok, ! warning, ✗ problem), in the user's language, followed by the fixes for any ! or ✗ lines. If `python3` and `python` are both missing, say that Python 3.9+ is needed (macOS includes `python3`; on Windows install it from python.org and tick "Add python.exe to PATH").

To see what jigkit has recorded in this project: `python3 "${CLAUDE_PLUGIN_ROOT}/lib/jk.py" history --stats`.
