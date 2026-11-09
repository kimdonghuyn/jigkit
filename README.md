<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/banner-dark.png">
    <img alt="jigkit — Put your AI in a jig. Same quality, every run." src="assets/banner-light.png" width="640">
  </picture>
</p>

<p align="center"><b>English</b> · <a href="README.ko.md">한국어</a></p>

> **Status: pre-alpha, work in progress.** Commands below are the plan for v0.1 and are not usable yet.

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

## Planned for v0.1

| Command | What it does |
|---|---|
| `/jigkit setup` | Detects your stack, test/build/lint commands and how you deploy, then saves them to `.jigkit/config` so everyone runs the same checks |
| `/jigkit done` | Runs the real checks on the current change, flags weakened tests, and returns approved / rejected / unverified |
| `/jigkit fix` | Paste a request from anywhere → clarity check → fix spec → fix → `done` gate → reply draft |
| `/jigkit doctor` | Checks python3, git, gh and whether your installed jigkit is the latest |

See [docs/ROADMAP.md](docs/ROADMAP.md) for what comes after (multi-project status, automatic intake of customer messages, team mode).

## Install

In Claude Code:

```
/plugin install jigkit --marketplace kimdonghuyn/jigkit
```

Restart Claude Code, then run `/jigkit doctor`.

## Requirements

- [Claude Code](https://code.claude.com)
- git, and Python 3.9+ as `python3` (preinstalled on macOS) or `python` — no `pip install`
- macOS, Linux and Windows are tested in CI

## License

[MIT](LICENSE)
