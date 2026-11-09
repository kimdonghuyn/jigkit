# Roadmap

**Who it is for:** people who build many things with AI — often solo or in a small team, on GitHub with a single `main` branch, on any stack, mostly on macOS.

**One line:** make "done" trustworthy, and keep things running after launch.

## Defaults

| | Default | Optional (team mode) |
|---|---|---|
| People | solo to 2–3 | roles, pair work |
| Repository | GitHub, `main` only | GitLab, branch rules, merge requests |
| Stack | any | Spring call-flow map as an add-on |
| Where requests come from | pasted from anywhere | connected sources (Slack, GitHub Issues, Jira…) |
| Setup | `/jigkit setup`, once | |

## v0.1 — evidence gate + operations request

- `/jigkit setup` — detect stack, check commands, deploy style, repository host; confirm; write `.jigkit/config`.
- `/jigkit done` — run the configured checks on the current change, detect weakened tests (removed asserts, added skips, changed expectations) → approved / rejected / unverified.
- `/jigkit fix` — normalise a pasted request → clarity checklist → fix spec → fix → `done` → reply draft.
- History — one JSON line per request in `.jigkit/history.jsonl`: request → decision → change → check result → cause.
- `/jigkit doctor` — python3, git, gh, installed version vs latest.

## v0.2 — build loop, many projects, automatic intake

- Solo feature flow: spec → tasks → `done` → ship.
- `/jigkit status --all` — which of my projects has failing checks, stale deploys or new security issues.
- Closed-judgment helper (`decide`): code builds candidates, a fast model picks, code validates; low confidence falls back to the main model, then to you.
- Automatic intake of customer messages without running a server: GitHub issue opened → cloud scheduled task; connected apps polled on a schedule. Then an "instant URL" — one receiver file generated for your framework that accepts any payload, masks personal data and starts a cloud run.
- Automation levels: 0 notify · 1 draft (default) · 2 fix PR · 3 auto-reply for proven categories. Never automatic: refunds, data deletion, account changes, deploys.

## v0.3 — team mode and learning

- Merge-request mode, branch rules, pair work, request sources (Slack, GitHub/GitLab issues, Jira).
- Cause categories on every closed request; repeated causes propose a new check or test (a human adopts it).
- Drift check: specs vs what is actually deployed (OpenAPI, call-flow map).

## v1.0

- Model-by-model evaluation of the core skills.
- Two outside users complete the loop without help.

## Out of scope for now

Codex/Cursor support, a web dashboard, autonomous loops that run without human checkpoints.
