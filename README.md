<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/banner-dark.png">
    <img alt="jigkit — Put your AI in a jig. Same quality, every run." src="assets/banner-light.png" width="640">
  </picture>
</p>

<p align="center"><b>English</b> · <a href="README.ko.md">한국어</a></p>

> **Status: v0.1, early.** Every command below runs and is tested on macOS, Linux and Windows. Verified end to end: a Next.js website. The Supabase, Toss Payments and Resend parts are generated and checked, but have not yet been run against the real services.

A **jig** is the workshop fixture that holds a workpiece so every cut comes out the same, no matter who makes it. **jigkit** is a Claude Code plugin that does that for work built with AI:

- **Trust "done".** An AI saying "finished" is not evidence. jigkit runs your real checks — tests, build, lint — and reports **approved / rejected / unverified**. Only executed checks can approve; a model can only block.
- **Keep it running after launch.** Bug reports, customer messages and requests arrive from anywhere. jigkit turns each one into a clear spec, a verified fix and a reply draft, and keeps a one-line history of what happened and why.
- **Same quality, whoever runs it.** Rules live in scripts, not in prose a model has to reinterpret every time — so a teammate, a different model or you next month get the same result.

## Principles

| | Who does it | Example |
|---|---|---|
| ① Code | Python scripts (standard library only) | run checks, detect a weakened test, read config |
| ② Closed judgment | a fast model picks from candidates the code built | "which feature is this request about?" |
| ③ Open judgment | your main model | write the fix, the spec, the reply |
| ④ Human | you | merge, deploy, send, delete |

If a rule can be code, it is code. A model's answer is checked by code before it is used. Anything hard to undo waits for you.

## Commands

| Command | What it does |
|---|---|
| `/jigkit:start` | The front door: the whole path as a numbered map (decide what to make → starting point → visitor paths → look → check before going live → online → keep it running), where this project stands on it, and the one thing to do next. Works in an empty folder. Reads only |
| `/jigkit:plan` | The start interview: who it is for, what it does, ten fixed answers, the first journey — then the environment that fits (app, hosting, database, sign-in, payments, mail, analytics, errors, uptime, backups), each part with a reason and a grade: **ready** (a verified recipe), **recipe** (generated with code, tests and a journey, awaiting one recorded real run) or **guided** (no recipe yet, so unverified). Nobody is asked to pick a stack |
| `/jigkit:new` | Creates the project from the plan: the official generator, then jigkit's recipe (tests, a first journey with its browser test, lint, typecheck, CI, metadata, legal drafts, project rules), install, first commit, jigkit config — and it counts as created only when `done` approves it. Fails at a named step or not at all. Ready today: a Next.js website; with a recipe: Supabase database and magic-link sign-in (server and browser clients, `/login` → `/auth/callback` → `/account`, a profiles table with row-level security, the sign-in journey and its browser test), Toss Payments (the widget on `/pay`, server-side confirm with the secret key, amount checked on the server, the pay journey) and Resend mail (one server function, logs instead of sending without a key) — each with its unit tests and its keys in `.env.example` |
| `/jigkit:setup` | Detects your stack, test/build/lint commands and how you deploy, then saves them to `.jigkit/config` so everyone runs the same checks |
| `/jigkit:done` | Runs the real checks on the current change, runs the tests *as they were before* against the new code, flags weakened tests, checks user journeys, and returns approved / rejected / unverified — each with what happened and the recommended answer in plain words |
| `/jigkit:design` | Journey first (steps, screens, when each piece of data is needed), then real reference screens you pick for every step — checked as code: every screen covered, at least two products, no copying one app |
| `/jigkit:launch` | Builds and starts your site, then checks what people, search engines and link previews see: titles and descriptions, share image, sitemap, robots.txt, 404, icon, security headers, privacy policy and terms. Works on the live address too. Every approval says what it did **not** check (how pages look, speed, anything behind a login) |
| `/jigkit:screen` | What a person sees, measured in a real browser at 1440, 768 and 390px: headlines over three lines, sideways scrolling, unreadable contrast, text under 13px, buttons too small for a thumb, broken images, uneven margins, blank stretches, text hidden under reduced motion, emoji icons, gradients, resting shadows. A screenshot per page and width. Taste is not measured |
| `/jigkit:deploy` | Going online with a person pressing the button. Before: refuses unapproved, unpushed or secret-carrying work and lists the settings the host will ask for (from `.env.example`). Then the host's steps in plain words (Vercel for a website), one at a time. After: checks the live address like `launch`, walks the project's browser tests (`e2e`) against it, and records it. The same journey failing twice in a row stops and hands the next step to the person |
| `/jigkit:fix` | Paste a request from anywhere → clarity check → fix spec → fix → `done` gate → reply draft |
| `/jigkit:doctor` | Checks Python (3.9+), git, Node.js, gh and whether your installed jigkit is the latest — and says how to get what is missing on your operating system. In a project, one more line: the last seven days (`done` runs and verdicts, "finished" claims that did not hold, fixes, rules waiting for a decision), so a new model or rule shows as a number |

### From the idea, not from a framework

`plan` asks what you want to make and derives the environment from the answers; it never asks which framework or database you prefer. The table behind it prefers services a non-developer can operate from a dashboard, a free tier to start, an easy way back, and an official generator. Every part is graded honestly: jigkit only vouches for parts it has generated and approved end to end (today: a Next.js website); anything else is set up as *guided* and stays unverified until a recipe exists — and each guided request is recorded, so the next recipe is chosen from what people actually ask for.

### The gate is a hook, not a reminder

jigkit ships a Claude Code **Stop hook**: when the assistant is about to end its turn and something changed since the last approval, `done` runs by itself. A rejected change blocks the turn with the report, so the assistant cannot say "done" first and verify later. Projects without a `.jigkit/config.json` are never touched, and a session is blocked at most three times in a row.

### Did the code get fixed, or the tests?

A pattern can only catch the shortcuts it knows (a removed assert, a skip, a changed value). So when a change touches test files, `done` also puts the tests back the way they were and runs them against the new code. If the old tests fail where the new ones pass, the test change is what made the suite green — and that blocks until a human gives the reason. A mocked-out function, a tautology, a widened tolerance or an early return all show up the same way.

### A rejection that repeats becomes a rule

Every `done` rejection is already in `.jigkit/history.jsonl`. When the same reason rejects twice — a check that keeps failing at the moment work is called done, tests that keep getting weakened, a check that keeps timing out — `done` prints a `lesson:` line and `jk lessons` lists every repeated reason with a plain suggestion (run that check earlier, write down that failing tests are reported rather than edited, raise or split a timeout). Code counts; the person decides: `lessons --decide <key> --as promoted|dismissed --text "<their words>"` records the decision in `.jigkit/lessons.json`, so a candidate is shown once and a promoted rule goes into the project's rules file in the person's own sentence. The assistant may propose; it may never promote.

### Journeys: start from the user, not the screen

A journey (`journeys/<id>.md`) is the path a person walks through your product — browse → product → checkout → order — and, for every piece of data on the way, **when** it is needed: `now`, `cached`, `live`, `later` or `batch`. The timing decides the structure: `jk journey` shows the simplest pattern your stack uses for each (for Next.js 16: `'use cache'`, `<Suspense>`, `after()`…), and anything but `now` needs a written reason.

`done` then checks, as code: every step's screen exists, every step records a funnel event `<journey>.<step>` (so drop-off can be counted), and a browser test walks the whole journey and sees those events in order. A full example is in [docs/examples/nextjs-shop](docs/examples/nextjs-shop/).

See [docs/ROADMAP.md](docs/ROADMAP.md) for what comes after (real-service runs for the parts, operations checks after launch, multi-project status, automatic intake of customer messages, team mode).

## Install

In Claude Code, two commands:

```
/plugin marketplace add kimdonghuyn/jigkit
/plugin install jigkit@jigkit
```

Restart Claude Code, then run `/jigkit:doctor`. It checks everything below and, for anything missing, tells you how to get it on your operating system.

## What you need

- [Claude Code](https://code.claude.com)
- **git** — on macOS, run `xcode-select --install`; on Windows, [git-scm.com](https://git-scm.com)
- **Python 3.9 or newer** — macOS has it already (`python3`); on Windows, [python.org](https://python.org) and tick "Add python.exe to PATH". jigkit never runs `pip install`
- **Node.js 20 or newer** — for web projects: the LTS installer from [nodejs.org](https://nodejs.org)
- macOS, Linux and Windows are tested in CI

### Never installed any of this before?

Install them in this order: Node.js, git, Python (Windows only), then Claude Code. Each one is a normal installer. When all four are in, open Claude Code in an empty folder, run the two install commands above, restart, and run `/jigkit:doctor` — it will tell you if anything is still missing. jigkit itself installs nothing without asking.

## License

[MIT](LICENSE)
