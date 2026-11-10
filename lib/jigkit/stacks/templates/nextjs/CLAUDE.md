@AGENTS.md

# Project rules

Set up by `jigkit new` (stack: nextjs). Keep these rules unless the team agrees to change them.

## Where code goes

| Folder | What belongs there |
|---|---|
| `src/app/` | Routes, layouts and page composition only. Keep pages thin. |
| `src/components/` | UI components. Mark interactive ones with `"use client"`. |
| `src/lib/` | Plain TypeScript logic — no React, no Next.js imports. Easiest to test. |
| `src/server/` | Code that may only run on the server: database access, secrets, calls to paid APIs. Never import it from a client component. |

When logic grows inside a page or component, move it to `src/lib/` and test it there.

## Journeys

A journey is the path a person walks through the product: `journeys/<id>.md` lists the steps
(each with its screen) and, for every piece of data, **when** it is needed — `now`, `cached`,
`live`, `later` or `batch`. Run `jk journey` to see the pattern this stack uses for each.

- Each step records a funnel event `<journey>.<step>` with `<FunnelStep event="…" />`, written
  literally so drop-off can be counted.
- `e2e/<journey>.spec.ts` walks every step in a real browser and checks the events, in order.
- Prefer `now`. Anything else needs a reason in the `why` column.

## Tests

- Every module in `src/lib/` has a test next to it: `name.ts` → `name.test.ts`.
- A bug fix comes with a test that fails before the fix.
- Never delete, skip or loosen a test to make the suite pass. If a test is wrong, say so and ask.

## Before saying "done"

Run `/jigkit:done`. It checks the journeys, runs lint, typecheck, test, build and the browser tests, and refuses an approval when tests were weakened. Without jigkit, run the same checks:

```bash
npm run lint && npm run typecheck && npm test && npm run build && npm run e2e
```

## Public pages and launch

- Site name, description and address live in `src/lib/site.ts`. Every public page exports
  `metadata = pageMetadata({...})` (title, description, canonical address, share preview) and is listed
  in `src/app/sitemap.ts`. Pages that belong to one visitor (checkout, account, orders) use
  `privateMetadata()` and are disallowed in `src/app/robots.ts`.
- Security headers are set in `next.config.ts`. Do not remove them.
- Before launch and after every deploy, run `/jigkit:launch`. Never hide a public page (noindex,
  sitemap, robots) to make it pass.
- `{{…}}` marks text only the owner can provide (legal name, data practices, contact). Ask; never invent it.

## Configuration

Secrets live in `.env.local` (never committed). When you add the first environment variable, also add it to `.env.example` with a comment and no real value.
