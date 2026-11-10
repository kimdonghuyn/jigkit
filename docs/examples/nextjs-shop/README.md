# Next.js shop — a journey, end to end

The files a person adds on top of the `jigkit new nextjs` starter to build one journey:
browse → product → checkout → order. `jk done` approved it from a clean build on 2026-11-10
(journey, test, typecheck, lint, build and e2e executed and passed).

| File | Role |
|---|---|
| `journeys/purchase.md` | The journey: steps, screens, and when each piece of data is needed |
| `src/app/page.tsx` | `cached` product list: `'use cache'` + `cacheLife("hours")` |
| `src/app/products/[id]/page.tsx` | `now` stock: `<Suspense>` + `await connection()` |
| `src/app/checkout/` | `now` payment through a Server Action; the email is queued and sent with `after()` (`later`) |
| `src/server/` | Orders and the in-memory queue, with unit tests |
| `e2e/purchase.spec.ts` | Walks every step in a browser and checks the funnel events in order |

What `jk done` caught while this was built:

- `export const revalidate` / `dynamic` fail the build in Next.js 16 (Cache Components).
- On a fresh clone `tsc` fails on `LayoutProps` until `next typegen` runs.
- The browser test read the funnel before hydration recorded it; it now polls.
- `next dev` compiled pages on first visit slowly enough to time out a step; the browser test now
  runs against the production build.
- Removing the checkout funnel event and the order page: `journey` and `e2e` both rejected.
