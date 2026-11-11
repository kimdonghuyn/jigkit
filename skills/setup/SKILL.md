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
   - Lines marked `[optional]` (browser / end-to-end tests) are slower and need a browser; ask whether to include them.
   - Show every `!` warning. An `.env.example` without `.env.local` means a build may fail for configuration, not code — tell the user before the first run.
3. Use what was found as it is — say what was chosen and why in one line each — and write it. Ask only when nothing was found, or when the person says a command is wrong. (A person who does not know what a build command is cannot confirm one.)
   - As they are: `python3 "${CLAUDE_PLUGIN_ROOT}/lib/jk.py" config write-detected` (add `--include e2e` for chosen optional checks)
   - Changed: write the final JSON (`{"checks": [{"name": "test", "run": "npm test"}, …]}` — optional `"cwd"` per check, optional top-level `"timeout"` in seconds) to a temporary file outside the repository and run `python3 "${CLAUDE_PLUGIN_ROOT}/lib/jk.py" config write --file <that file>`.
   Keep placeholders as detected: `{python}`, `{gradlew}`, `{mvnw}` are resolved on each machine so the committed config works on macOS, Linux and Windows.
4. **No test check?** Say plainly that `/jigkit:done` can then only prove the project builds and lints. Offer the smallest test setup for the detected stack, and install nothing until the user agrees:
   - Next.js / React / Vite: Vitest with one test for a real function or component the project already has (add a `"test": "vitest run"` script); Playwright smoke test (home page loads) as an optional `e2e` check.
   - Python: pytest with one test. Go / Rust: one `_test.go` / `#[test]` next to existing code.
   Then re-run detect so the new `test` check is picked up.
5. Offer a first run so a wrong command shows up now, not later: `python3 "${CLAUDE_PLUGIN_ROOT}/lib/jk.py" done --no-history`.
6. Tell the user to commit `.jigkit/config.json` and `.gitattributes` (setup adds `merge=union` for `.jigkit/history.jsonl`, so history never conflicts between branches). Do not commit for them unless asked.

Reply in the user's language. Never add a check the user did not confirm.
