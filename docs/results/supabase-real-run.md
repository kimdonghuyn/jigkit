# Supabase part — first run against a real project (2026-12-05)

The Supabase part (`lib/jigkit/stacks/templates/parts/supabase/`) had only ever been generated and checked with placeholder keys. This is the first run against a real, free-plan Supabase project. One person, one laptop (macOS, Node 24.22), a project created with the dashboard's default settings.

## What was done

1. `jk new` from a plan that picks `supabase-postgres` and `supabase-auth` (the bakery example, which also picks Toss and Resend): **CREATED**, `done` approved all six checks (journey, test, typecheck, lint, build, e2e).
2. The owner pasted the Project URL and the anon public key into `.env.local`, and ran `supabase/migrations/0001_profiles.sql` in the dashboard's SQL editor.
3. `npm run dev`, `/login` with the owner's own address, the link opened in the same browser.

## What was observed

| | How it is known | Result |
|---|---|---|
| The link is sent | dev server log: `sendLink` returned to `/login?sent=1` (twice) | works |
| The link signs the person in | dev server log: `/auth/callback?code=…` → 307 → `/account` 200; the owner's screenshot of `/account` showing their address | works |
| `http://localhost:3000/auth/callback` is accepted as the link's destination | the callback was reached on localhost | works; the owner reports changing nothing under Authentication → URL Configuration |
| The SQL file runs | owner's report | reported as run without error; not observed by jigkit |
| A `profiles` row is created on sign-up | owner's report | reported fine; **not observed by jigkit** — nothing in the generated app reads the table |
| `SUPABASE_E2E_EMAIL=… npm run e2e` | — | **not run** |

## What it found

Four requests and three link clicks produced the same sentence, "The link could not be sent", for three different things:

- **Asking again within about a minute.** Supabase refused the second and third mail (answers in 0.3–0.5 s; a later request succeeded). The page said the link could not be sent — while a link was in fact on its way.
- **An old link.** Supabase sent the browser back with `error_code=otp_expired`; the callback did not read it.
- **A link that could not be exchanged.** The first link, clicked after asking again, came back with a code that the exchange refused. The likely cause is that asking again replaces the value the browser keeps for the exchange, so only the newest link works; this was not isolated in a separate run.

**Fixed in 0.1.1:** `src/lib/sign-in-error.ts` names the reason (`wait`, `expired`, `link`, `send`) with a sentence each, unit-tested; the "check your email" screen says that only the newest link works. Checked on the same project: `/auth/callback?error_code=otp_expired` → `/login?error=expired`; a code Supabase does not know → `/login?error=link`; `done` approved the changed project (eight check runs, including tests-as-before).

Not checked against the real service: that the "asked too soon" refusal carries status 429 or a `rate_limit` code. The mapping follows the error codes in the installed `@supabase/auth-js` (`over_email_send_rate_limit`); the refusal itself was only seen as a fast failure.

## Open

- **The database half is unproven.** Sign-in was walked end to end; the `profiles` table was created but no generated screen reads or writes it, so `supabase-postgres` has no executed check behind it.
- The dashboard's project form recommends turning off "Grant API access to new tables automatically". The migration has no `grant` statements, so a project created that way may not be able to read `profiles` through the API. Not tried.
- A free project pauses after a period without use; this one had to be resumed before the run.
