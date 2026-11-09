# Build log

How jigkit was made, in order — decisions, dead ends and numbers. Written as it happens; numbers come from git and from recorded runs (see [METRICS.md](METRICS.md)).

## Before jigkit — a ten-day internal tool

jigkit started as an internal Claude Code plugin the author built for his own team: design docs, a feature workflow (start → design → build → ship → close), a call-flow map for Spring projects, OpenAPI diffing, and handling of fix requests. Ten days, seventeen versions, one author.

On 2026-11-09 a review asked a blunt question — *could other people actually run this?* — and the answer was "not yet". What the review found became jigkit's design:

- **The tool trusted itself.** Closing a feature checked for uncommitted work only in the folder it ran from, so a feature worktree with unsaved files could pass and then be deleted. Found by writing a test that reproduced it; the old code passed a case that should have failed.
- **It failed silently on other projects.** The call-flow map assumed one company's table prefix and folder layout. On a different team's Spring project it reported **773 API endpoints and 0 tables — with no warning**. On a multi-module project it could not start at all. After making it detect structure instead of assuming it: 0 → 115 tables, 0 → 39 tables, and a multi-module project that now runs.
- **Assumptions hid real bugs.** Once the table prefix was no longer assumed, a comment in a SQL file — "use CREATE TABLE IF NOT EXISTS only" (in Korean) — was parsed as a table named after the Korean word that followed, swallowing the real table definition. The old prefix filter had been hiding it by luck.
- **Rules lived in prose.** Long instruction files asked the model to apply rules that were really just tables and lookups. Different models, different results.
- **"Done" meant "the model said so".** Nothing required an executed check before reporting a fix as finished.

So jigkit is built around four boxes — ① code, ② closed judgment (a fast model picks from candidates code built; code validates), ③ open judgment, ④ human — and one rule: **only executed checks can approve.** The rule was borrowed from the evaluation pipeline of [Ouroboros](https://github.com/Q00/ouroboros), where model review may withhold approval but never grant it.

## 2026-11-09

- **Name and logo.** "jigkit": a jig holds a workpiece so every cut comes out the same. Logo: a J-shaped clamp holding an AI sparkle.
- **Target.** People who build many things with AI — solo or small teams, GitHub, any stack, mostly macOS. Team process becomes optional.
- **Repository.** Private until v0.1 works; MIT. CI on Linux for pushes, macOS/Linux/Windows on demand. First CI run failed: the newest Ubuntu runner no longer ships Python 3.9. Kept 3.9 support anyway — macOS's preinstalled `python3` is 3.9.6, and the CI now runs the tests with that interpreter and nothing else installed.
- **14:19 KST — v0.1 build starts.** Metrics fixed first in [METRICS.md](METRICS.md).
- **Core.** Shared library (`lib/jigkit`): detect checks from manifests, run them, find weakened tests, three verdicts, append-only history, doctor; four skills on top (setup, done, fix, doctor). A committed config is shared across operating systems, so commands carry placeholders — `{python}`, `{gradlew}`, `{mvnw}` — resolved on each machine.
- **First dogfood run.** jigkit set itself up, ran its 39 tests and approved. Caught on the way: writing files with `Path.write_text(newline=…)` would have broken on macOS's Python 3.9 (the argument arrived in 3.10).
- **Measure → tune → re-measure.** First benchmark on 9 open-source projects: weakened tests caught in 85.8% of seeded cases — 100% for JavaScript, Go, Python and Java, but **4 of 38 for Rust** (its unit tests live inside `src/`) and 29 of 39 for Ruby (skips without parentheses). On real history, 15% of commits touching tests were flagged, and a hand-labelled sample showed 9 of 30 flags were false alarms. Each labelled false alarm became a rule; each rule became a test. After two rounds: **99.0%** of seeded weakenings caught (100% on four Next.js apps), commits blocked down to 9.3%, and 24 of 30 blocking commits were real removals of checks — including express's *"disable test for 4.x which is failing in v5"* and dub's *"Remove the table editor tests that were failing CI."* Full numbers: [results](results/README.md).
- **Next.js, the stack most of our audience uses.** A fresh `create-next-app` has no test script, so "approved" would only mean "it builds". Approvals without a test are now labelled *build/lint only*, `setup` warns and offers a minimal test, `.env.example` without `.env` is flagged before a build fails for configuration reasons, and e2e scripts are offered as optional. Found in a popular commerce template: its script named `test` runs a code formatter. jigkit now checks that a "test" script actually reaches a test runner.
- **The gate blocked its author.** Right after the assistant said the work was finished, `done` rejected jigkit's own change: test data for skip detection (`'xit "parses" do'` inside a string) looked like a skip. Rule: string contents are ignored when looking for skips and assertions. Then approved.
