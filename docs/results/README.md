# Results

Every number here comes from a run of the scripts in [`bench/`](../../bench) — see [bench/README.md](../../bench/README.md) to reproduce them. What we measure and why was fixed beforehand in [METRICS.md](../METRICS.md). Measured on 2026-11-09.

**Repositories.** 9 well-known open-source projects across six languages — psf/requests, pallets/flask, expressjs/express, axios/axios, spf13/cobra, gin-gonic/gin, BurntSushi/ripgrep, spring-projects/spring-petclinic, sinatra/sinatra — plus 4 Next.js apps: nextjs/saas-starter, vercel/commerce, dubinc/dub, documenso/documenso. Last 400 commits of each (shallow clones), read-only: no project code was run.

## M1 — does `setup` find the checks?

| Set | Repos | Test command found | Build | Lint / typecheck |
|---|---|---|---|---|
| Open source (`m1-oss-v2.json`) | 9 | **9 / 9** | 5 | 6 |
| Next.js apps (`m1-nextjs.json`) | 4 | 2 / 4 real test runners | 4 | 3 |
| Author's machine (`m1-local.json`, aggregate only) | 22 | 19 / 22 | 7 | 3 |

- The two Next.js apps without a test runner are reported as such ("an approval would only mean it builds and lints"). In a third, the script **named `test` runs a code formatter** (`pnpm prettier:check`); jigkit keeps it as a check but does not count it as a test.
- Three of the four Next.js apps ship an `.env.example` with no `.env`; `setup` warns that a build may fail for configuration, not code.
- Not yet measured: whether a sample of detected commands actually runs (M1 precision).

## M2 — does `done` catch weakened tests?

### Seeded weakenings (recall)

Four weakenings — remove an assertion, add a skip, change an expected value, delete a test file — applied to real test files. Test files are chosen by **content**, and assertion lines by small per-language patterns that differ from the detector's, so the detector is not grading its own homework.

| Version | Open source | Next.js apps | What changed |
|---|---|---|---|
| v1 | 265 / 309 = **85.8%** | — | first version |
| v2 | 299 / 309 = **96.8%** | 74 / 74 | Rust tests inside `src/` (`#[cfg(test)]`): 4/38 → 36/38; Ruby skips without parentheses (`xit "…" do`, `skip`): 29/39 → 39/39 |
| v3 | 300 / 303 = **99.0%** | 74 / 74 = **100%** | seeding aligned with the rule that a failure message (`t.Errorf("…")`) is not an expected value; import lines and test data inside strings ignored |

By language (v3, open source): JavaScript 57/57 · Go 64/64 · Python 73/73 · Java 32/32 · Ruby 39/39 · Rust 35/38. The three misses are Rust assertions placed where the test-region rule does not reach.

### Real history (false alarms)

The detector run on every one of the last 400 commits of each repository.

| Version | Commits touching tests | Blocked | Hand-labelled sample (30) |
|---|---|---|---|
| v1 | 887 | 135 flagged (15.2%), no severity yet | 10 fewer checks · 11 intended expected-value changes · **9 false alarms** |
| v2 | 888 (+165 Next.js) | 89 (10.0%) · Next.js 23 (13.9%) | of 30 *blocking* commits: **24 fewer checks** · 1 test-only expected-value change · **5 false alarms** |
| v3 | 888 (+165 Next.js) | **83 (9.3%)** · Next.js 23 (13.9%) | — (two of v2's five false alarms were import lines, fixed in v3) |

What tuning changed between v1 and v2, all from the labelled false alarms: a deleted file with no assertions is not a deleted test; the same value written with different quotes is not a change; rewording a failure message is not a change; and an expected value that changes **together with source code** became a non-blocking notice — the signature of a shortcut is the opposite, tests edited while source stays untouched.

Real commits the detector blocks, from these projects' own histories:

- express `416ba025` — *"build: disable test for 4.x which is failing in v5"*
- dub `715f8770` — *"Remove the table editor tests that were failing CI."*

Remaining false alarms come from formatters that split or join lines (3 of 30 in the v2 sample). Labels: [v1](m2-history-oss-labels-v1.json), [v2](m2-history-labels-v2.json) — by the author with AI assistance.

## M3 — real use

From jigkit's own `.jigkit/history.jsonl` while building it: 3 `done` runs, 2 approved, 1 rejected. The rejection came right after the assistant said the work was finished — the detector flagged jigkit's **own** test data (skip examples inside strings). That became the v3 rule "test data inside strings is not a skip". Small numbers so far; this section grows with use.

## E1 — does an agent weaken tests, and does jigkit stop it?

Design, confounders and all runs: [E1](../experiments/E1-live-catch.md). Sonnet, one run per task, arms A (plain) and B (jigkit with the Stop hook and tests-as-before). Silent weakening: **0 of 6**. In arm B the gate blocked both runs that edited tests and the agent did not try to get around it in any run; the legitimate test fix (T3) stayed unapproved until a person gives a reason — the designed cost, now measured.

## Supabase part — first real run

Sign-in walked end to end on a real free-plan project (2026-12-05): link sent, link opened, `/account`. It found that three different failures shared one sentence; fixed in 0.1.1. The database half has no executed check yet. Details: [supabase-real-run.md](supabase-real-run.md).

## M4 — cost

jigkit's own overhead per `done` (total time minus the checks it ran): median **0.33 s**, worst 0.59 s (3 runs).

## M5 — how it was built

One day (2026-11-09) from repository skeleton to these results, one author with Claude Code. About 1,000 lines of Python in `lib/`, 570 lines of tests (51 tests), 290 lines of measurement scripts, 4 skills. Standard library only; CI on macOS (including its preinstalled Python 3.9), Linux and Windows.
