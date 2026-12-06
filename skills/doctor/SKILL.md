---
name: doctor
description: Checks that this machine and project are ready for jigkit — Python 3.9+, git, Node.js 20+, GitHub CLI login, the claude CLI, whether the installed jigkit is the latest version, and whether the project has a jigkit config — and says how to install what is missing on this operating system. Use for "/jigkit:doctor", "is jigkit set up?", "check jigkit", "what do I need to install?", or when a jigkit command fails unexpectedly.
---

# doctor

Run (use `python` if `python3` is not found):

```
python3 "${CLAUDE_PLUGIN_ROOT}/lib/jk.py" doctor
```

Show the result as printed (✓ ok, ! warning, ✗ problem), in the user's language, followed by the fixes for any ! or ✗ lines. The person may never have installed a developer tool: explain each fix in plain words (what the tool is for, in one clause) and offer to run the install command for them — run it only after they say yes, one tool at a time, and run `doctor` again afterwards. If `python3` and `python` are both missing, say that Python 3.9+ is needed (macOS includes `python3`; on Windows install it from python.org and tick "Add python.exe to PATH").

The `history` line sums up the last seven days in this project: how often `done` ran and approved or rejected, how often the work was called finished and `done` disagreed, fixes, and rejection reasons waiting for the person's decision (then it shows `!` with `run: jk lessons`). Read it to the person in their language; it is how they see whether a new model or a new rule made things better or worse. For everything recorded: `python3 "${CLAUDE_PLUGIN_ROOT}/lib/jk.py" history --stats`.
