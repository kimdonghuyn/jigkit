# Roadmap

**Who it is for:** someone who builds with AI and may never have developed or launched anything — solo or a small team, on GitHub with a single `main` branch, mostly on macOS.

**One line:** from an idea to a site that is launched and keeps running, at the same quality whoever runs it.

**The test of every step:** can that person get from install → idea → build → launch check → deploy → operations → the next project by following jigkit alone? The audit behind this list is in [AUDIT.ko.md](AUDIT.ko.md).

## Defaults

| | Default | Optional (team mode) |
|---|---|---|
| People | solo to 2–3 | roles, pair work |
| Repository | GitHub, `main` only | GitLab, branch rules, merge requests |
| Stack | `setup` / `done` / `fix`: any stack. `new`: what `plan` derives — today a Next.js website | more recipes, chosen from recorded *guided* requests |
| Hosting | Vercel | |
| Where requests come from | pasted from anywhere | connected sources (Slack, GitHub Issues, Jira…) |

## v0.1 — one path, from idea to live (built)

- `/jigkit:start` — where the project stands and the one next step.
- `/jigkit:plan` — the start interview; code derives the environment and grades each part **ready**, **recipe** or **guided**.
- `/jigkit:new` — official generator + jigkit's recipe; created only when `done` approves. Ready: Next.js website. Recipe: Supabase (database, magic-link sign-in), Toss Payments, Resend.
- `/jigkit:design` — journeys, then reference screens a person picks.
- `/jigkit:done` — executed checks only; tests as they were, run on the code as it is; weakened tests and journeys; plain words. Runs by itself from the Stop hook.
- `/jigkit:screen` — what a person sees, measured in a real browser at three widths.
- `/jigkit:launch` — what search engines and link previews see, on the built site or the live address.
- `/jigkit:deploy` — a person presses the button; code checks before and after.
- `/jigkit:fix`, `/jigkit:setup`, `/jigkit:doctor`, history in `.jigkit/history.jsonl`.

## Next — before calling the path proven

- **Real runs for the three parts.** Supabase, Toss Payments and Resend each run once with real keys and the result is recorded; only then do they move from *recipe* to *ready*.
- **One real idea, end to end.** `plan → new → design → done → screen → launch → deploy` on a real service, not an invented example, with the record published.
- **Structure rules as code.** The Next.js recipe's rules (server code never imported from the client, and the like) enforced by lint and `server-only`, not by a sentence in `CLAUDE.md`.
- **The design gate.** `launch` does not approve without a recorded reference choice; drafts → pick → apply becomes a step, not something done by hand.
- **Skill evaluation.** Does the assistant ever say "done" on a rejection, invent a link, or answer a non-developer in developer words?

## v0.2 — operations, many projects, automatic intake

- **After launch:** the live address checked on a schedule, error alerts, dependency security updates, a backup check, and a drop-off report from the funnel events the journeys already record.
- `/jigkit:status --all` — which of my projects has failing checks, stale deploys or new security issues; a way for existing projects to follow recipe improvements.
- **More recipes,** in the order people ask for them: Stripe, Sentry, uptime monitoring; then other apps (Expo, FastAPI).
- Closed-judgment helper (`decide`): code builds candidates, a fast model picks, code validates; low confidence falls back to the main model, then to you.
- Automatic intake of customer messages without running a server: GitHub issue opened → cloud scheduled task; connected apps polled on a schedule.
- Automation levels: 0 notify · 1 draft (default) · 2 fix PR · 3 auto-reply for proven categories. Never automatic: refunds, data deletion, account changes, deploys.

## v0.3 — team mode and learning

- Merge-request mode, branch rules, pair work, request sources (Slack, GitHub/GitLab issues, Jira).
- Cause categories on every closed request; repeated causes propose a new check or test (a human adopts it).
- Drift check: specs vs what is actually deployed.

## v1.0

- "Same quality" measured: the same idea run several times, by different people and models, with the results compared.
- Model-by-model evaluation of the core skills.
- Two outside users complete the loop without help.

## Out of scope for now

Codex/Cursor support, a web dashboard, autonomous loops that run without human checkpoints.
