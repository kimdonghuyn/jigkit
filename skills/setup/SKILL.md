---
name: setup
description: Sets up jigkit in the current project — detects the stack and the test / build / lint commands from manifest files, confirms them with the user, and saves them to .jigkit/config.json so everyone (and every model) runs the same checks. Use for "/jigkit:setup", "set up jigkit", or when /jigkit:done reports the project is not set up.
---

# setup — the same checks, whoever runs them

1. Detect (reads manifest files only; runs nothing). Use `python` if `python3` is not found:
   ```
   python3 "${CLAUDE_PLUGIN_ROOT}/lib/jk.py" detect
   ```
2. Show the user what was found as a short table — check name, command, folder, and the **reason** (the `←` part). Mention the detected stack, deploy target and repository host. If nothing was found, ask how they test, build or lint.
3. Ask one question: use these as they are, or change something (add, remove, edit a command)?
   - As they are: `python3 "${CLAUDE_PLUGIN_ROOT}/lib/jk.py" config write-detected`
   - Changed: write the final JSON (`{"checks": [{"name": "test", "run": "npm test"}, …]}` — optional `"cwd"` per check, optional top-level `"timeout"` in seconds) to a temporary file outside the repository and run `python3 "${CLAUDE_PLUGIN_ROOT}/lib/jk.py" config write --file <that file>`.
   Keep placeholders as detected: `{python}`, `{gradlew}`, `{mvnw}` are resolved on each machine so the committed config works on macOS, Linux and Windows.
4. Offer a first run so a wrong command shows up now, not later: `python3 "${CLAUDE_PLUGIN_ROOT}/lib/jk.py" done --no-history`.
5. Tell the user to commit `.jigkit/config.json` and `.gitattributes` (setup adds `merge=union` for `.jigkit/history.jsonl`, so history never conflicts between branches). Do not commit for them unless asked.

Reply in the user's language. Never add a check the user did not confirm.
