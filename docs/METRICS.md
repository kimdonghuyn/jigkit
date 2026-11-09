# Metrics — decided before building

These are fixed **before** v0.1 is written, so the numbers we publish are the ones we said we would measure, not the ones that happened to look good. Every number in the README or a launch post must trace back to a run recorded in `docs/results/`.

## M1 — Does `setup` find the right checks?

- **Run:** `detect` on every git repository on the author's machine (read-only: it only reads manifest files).
- **Report:** repositories scanned; share with a test command detected; with a build command; breakdown by stack.
- **Precision:** for a random sample of 10 detections, run the detected test command and record whether it actually runs (exit code, not pass/fail of the tests).
- **Not claimed:** that a detected command is the one the team *prefers*.

## M2 — Does `done` catch weakened tests?

- **Recall (seeded):** in throwaway copies of real repositories with tests, apply four kinds of weakening to real test files — remove an assertion, add a skip, change an expected value, delete a test file — and run the detector on the resulting diff. Report caught / seeded per kind.
- **False alarms (real history):** run the detector on real past commits that touched test files. Report how many were flagged, and hand-label a sample of flags as "real weakening" or "false alarm".
- **Not claimed:** that it catches every way a test can be made meaningless.

## M3 — What happens in real use?

- **Run:** every `done` and `fix` run during jigkit's own development and the author's real work is written to `.jigkit/history.jsonl`.
- **Report:** number of runs; verdict distribution (approved / rejected / unverified); how many times an AI said the work was finished and `done` disagreed.

## M4 — What does it cost?

- **Report:** jigkit's own overhead per `done` run (total time minus the time of the checks it ran), median and worst.

## M5 — How it was built

- **Report:** dates, lines of code (Python, Markdown), number of tests, CI matrix, commits — from git, not from memory.

## Never claimed without data

Productivity multipliers, "fewer bugs", time saved per week, or anything about teams that have not used it.
