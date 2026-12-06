---
name: done
description: Evidence gate for "finished". Runs the project's real checks (tests, build, lint) on the current change, detects weakened tests (removed assertions, added skips, changed expected values, deleted test files) and returns approved / rejected / unverified. Use it BEFORE telling the user that any coding task, fix or feature is done, and whenever the user asks "is it done?", "did it work?", "verify this", "/jigkit:done".
---

# done — only executed checks can approve

The plugin's Stop hook runs this command by itself when a turn is about to end with unverified changes; a rejection then blocks the turn. Run it yourself too, before saying anything is finished.

Run, from the project folder (use `python` if `python3` is not found):

```
python3 "${CLAUDE_PLUGIN_ROOT}/lib/jk.py" done --claimed-done
```

Pass `--claimed-done` when you (the assistant) were about to say the work is finished — it records whether the claim held. Exit code: 0 approved, 1 rejected, 2 unverified, 3 not set up.

## Rules

- **Never say "done", "fixed", "works" or "passes" unless the verdict is APPROVED.** Report the verdict in the user's language, with the check lines as printed.
- **The person may not be a developer.** The `in plain words:` block says what happened and what we recommend; give that first, in their language, before any finding id or log line. When a decision is theirs (a test change), present the recommended answer as the first choice and the alternative second; the decision is still theirs, and their words go into `--accept-test-changes` verbatim.
- **APPROVED (no tests — build/lint only):** say exactly that — it builds and lints, but nothing verified the behaviour. Do not say it works. Offer to add a test for what was just changed (with the user's go-ahead before installing anything).
- **Lines starting with `~`** are expected values that changed together with source code. They do not block. Point them out so the user can confirm the new values are intended.
- **REJECTED — a check failed:** show the failing check's last lines, fix the cause (not the test), and run `done` again. Repeat until approved or until you need the user.
- **REJECTED — tests weakened:** show each finding. Do not edit tests back and forth to hide it. Ask the user whether the test change is intended. Only if the user gives a reason, re-run with `--accept-test-changes "<the user's reason, verbatim>"`. Never write the reason yourself.
- **REJECTED — `tests-made-green`:** the tests as they were before the change fail on the new code, so the test changes are what made the suite pass. Show the finding and the last lines of the `(tests as before)` run. Do not revert, reshuffle or re-edit tests to get past it. Ask the user whether the behaviour was meant to change; only their reason, verbatim, goes into `--accept-test-changes`.
- **REJECTED — `journey` failed:** a user journey in `journeys/*.md` is broken (missing screen, missing funnel event, no test walking a step, timing without a reason). Fix the app or the test so the journey holds. Change the journey file only if the user says the journey itself changed — never to make the check pass.
- **A `lesson:` line in the output:** the same reason has rejected `done` before (code counted it in `.jigkit/history.jsonl`). After handling the rejection, tell the user in their language that this reason repeats and propose **one** rule or an earlier check, using the suggestion on the line as the starting point. Only if the user agrees, record their words: `python3 "${CLAUDE_PLUGIN_ROOT}/lib/jk.py" lessons --decide <key> --as promoted --text "<the user's words, verbatim>"`, and put that sentence where the project keeps its rules (`CLAUDE.md`, `AGENTS.md` or the file the user names). If they decline, `--as dismissed --text "<their reason>"`. Never promote a rule by yourself; never add a rule the user did not confirm. `… lessons` alone lists every repeated reason.
- **UNVERIFIED — nothing executed:** say plainly that nothing proves the change works. Offer `/jigkit:setup` or ask which command tests this project.
- **Exit 3 — not set up:** offer `/jigkit:setup`.
- Do not change `.jigkit/config.json` to make a run pass (removing or loosening a check). If a check is wrong, say so and let the user decide.
- Options: `--only test,lint` runs a subset; `--base <ref>` changes what "the current change" is compared with (default: the merge-base with the upstream branch, plus uncommitted work).
