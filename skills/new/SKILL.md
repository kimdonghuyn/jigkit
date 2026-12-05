---
name: new
description: Creates the project from the plan — runs the official generator for the chosen stack, adds jigkit's recipe (tests, journeys, lint, typecheck, CI, metadata, legal drafts, project rules), installs, makes the first commit, writes the jigkit config and only reports success when /jigkit:done approves the fresh project. Use for "/jigkit:new", "create the project", "set it up", "start building", after /jigkit:plan.
---

# new — the project, created and approved

Run from the folder the project should live in (empty, or holding only `product.md`). Use `python` if `python3` is not found:

```
python3 "${CLAUDE_PLUGIN_ROOT}/lib/jk.py" new
```

The stack comes from `product.md` through `plan` (the `app` part). Without a `product.md`, pass `--stack nextjs`. Exit code: 0 created, 3 failed — the output names the step.

Tell the person before starting: it takes **5–10 minutes**, downloads packages and a browser for the tests, and ends with the full check run (lint, typecheck, test, build, browser test). Then run it and wait; do not run other commands in the folder meanwhile.

## After the run

- **CREATED** — say in plain words that it worked and what exists now: a site that opens on their computer, with automatic checks, and draft pages for privacy and terms. Keep the step list and the check lines for when they ask.
  - **Show it to them, first.** The `see it:` line has the command and the address. Start the site in the background with that command, wait until the address answers, and ask the person to open it in their browser. Say what they will see — the site's name and one sentence — and that this is the starting point, not their service yet. Wait for them to look before going on. Leave it running while you work together.
- **CREATED with parts** (the first line says `nextjs + supabase`; the `connect later:` line lists them): the code for sign-in, payments or mail is in place but **not connected to the real service yet**, and the site runs without them. **Do not start account sign-ups now.** Say in one sentence that these need a free account each and can wait. Connect a part only when the person wants to try that feature, or when `/jigkit:deploy` lists its settings — then one service at a time, one step at a time, waiting for them after each.
- **Connecting Supabase**, when the time comes: create a free Supabase project (supabase.com), copy the Project URL and the anon public key from Project Settings → API into `.env.local` (the file is never committed; never the service-role key, never pasted into the chat), open the SQL editor and run `supabase/migrations/0001_profiles.sql`, then `npm run dev` and try `/login` with their own email. Only after that round trip works is the part verified; say so.
- **Connecting Toss**: payments are in place but keyed to nothing. Walk them through developers.tosspayments.com → API keys → the *test* client key and secret key into `.env.local`, then `/pay?amount=1000&name=Test` with Toss's test card. Live keys and the merchant contract come at launch; say that refunds are a person's action.
- **Connecting Resend**: mail logs instead of sending until `RESEND_API_KEY` and `MAIL_FROM` are set (resend.com → API Keys; the sending domain is verified under Domains with two DNS records). Nothing in the app emails anyone until then, by design.
- **FAILED at a step** — show the step and the lines under it. Explain what that step was doing in one sentence. Do not retry blindly:
  - `preflight`: a tool is missing or the folder is not empty — fix that (`/jigkit:doctor`), then run again.
  - `generate` or `install`: usually network or a registry hiccup; run once more. If it fails the same way twice, stop and show the person the lines.
  - `gate`: the fresh project did not pass its own checks. This is a recipe bug, not the person's fault: say so, keep the folder, and report it (the output lines are the report).
- A `note:` line about git name and email: pass it on; it matters for the commit history, not for the site.

## Rules

- `new` creates only stacks that `plan` marks **ready**. For a guided stack it exits 3 and says so; do not create something else instead (a website in place of a phone app) — tell the person the honest state and ask how they want to proceed.
- Never edit the generated tests, journeys or `.jigkit/config.json` to get the gate to pass.

## Then show the map

When this step ends — finished or not — run `python3 "${CLAUDE_PLUGIN_ROOT}/lib/jk.py" status` and show its map the way `/jigkit:start` does, so the person sees where they now stand on the whole path.
