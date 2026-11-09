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

## Tests

- Every module in `src/lib/` has a test next to it: `name.ts` → `name.test.ts`.
- A bug fix comes with a test that fails before the fix.
- Never delete, skip or loosen a test to make the suite pass. If a test is wrong, say so and ask.

## Before saying "done"

Run `/jigkit:done`. It runs lint, typecheck, test and build and refuses an approval when tests were weakened. Without jigkit, run the same checks:

```bash
npm run lint && npm run typecheck && npm test && npm run build
```

## Configuration

Secrets live in `.env.local` (never committed). When you add the first environment variable, also add it to `.env.example` with a comment and no real value.
