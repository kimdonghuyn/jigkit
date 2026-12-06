---
name: deploy
description: Going online, with a person pressing the button — checks that the project is ready (approved by done and launch, pushed to GitHub, no secrets in git), lists the exact settings the host will ask for, walks through the host's steps in plain words (Vercel for a website), and afterwards checks the live address and records it. Use for "/jigkit:deploy", "put it online", "deploy", "how do I publish this", "배포", "올리고 싶어", and after a deploy to check the live site.
---

# deploy — a person presses the button, jigkit checks both sides of it

jigkit never deploys. Putting a site online spends the person's accounts and is hard to take back. Your job is to make sure nothing unverified goes out, to say exactly what to click where, and to check the result.

Run from the project folder (`python` if `python3` is not found):

```
python3 "${CLAUDE_PLUGIN_ROOT}/lib/jk.py" deploy
```

Exit code: 0 ready, 1 not ready (the output says what blocks it), 3 no guided host for this project.

## Before

1. **NOT READY** — each `✗` line names one thing in the way, with `why` and `fix`. Explain it in the person's language and do the fix together where you can (commit, push, run `/jigkit:done` or `/jigkit:launch`). A `secrets` finding is urgent: take the file out of git and tell the person the keys in it must be changed. Never work around a block (never commit secrets, never skip the gate).
2. **READY** — go through the numbered steps **one at a time**, in the person's words, and wait for them to say they did it before the next. The person may never have used a hosting service: say what each screen is for, what a free plan covers, and that nothing here costs money until they add a paid feature.
   - The settings list comes from `.env.example`. For each key, say which service it belongs to and where in that service's dashboard the value is found. Never ask them to paste a value into the chat.
   - When they reach “Deploy”, stop. They press it. Ask them for the address Vercel shows when it finishes.

## After

```
python3 "${CLAUDE_PLUGIN_ROOT}/lib/jk.py" deploy --url https://the-address
```

- The project's browser tests (`e2e` checks) are run against the live address with `JIGKIT_URL` set, so the journeys are walked online, not only locally. Tests, reviews and the build can all pass and a change still fail at its first real call.
- **APPROVED** — say it is online, that the launch checks pass on the live address and how many journey checks walked it (or that none is configured); repeat the `not checked:` line in plain words. Remind them: every push to `main` deploys again, so `/jigkit:done` before each push matters more now.
- **REJECTED** — list each `✗` with its `why` and `fix` (the same ones `/jigkit:launch` uses). Common after a first deploy: `site-url` (the public address is not set — on Vercel it is automatic after the first deploy; run again), `header-hsts` (only on https), missing settings (a value not added in Vercel).
- **REJECTED — `journey`:** a journey failed on the live site. Show the step from the last lines, fix the cause (a host setting missing, a page that differs online — never the test), push, and run again.
- **REJECTED — `journey-repeat`:** the same journey failed twice in a row. **Stop.** Do not push a third attempt. Tell the person what failed both times in plain words; the next step is theirs.
- **UNVERIFIED** — the address did not answer: check it is spelled right and that the deploy finished.

## Rules

- Never run a host's CLI with the person's account, never store or echo their tokens, never deploy on their behalf.
- Rollback is a person's decision; show where it is (Deployments → Instant Rollback), do not do it for them.
- If `plan` marks the hosting as guided (not Vercel for a website), say that jigkit has no verified steps for that host yet and give the host's own documentation instead of inventing steps.

## Then show the map

When this step ends — finished or not — run `python3 "${CLAUDE_PLUGIN_ROOT}/lib/jk.py" status` and show its map the way `/jigkit:start` does, so the person sees where they now stand on the whole path.
