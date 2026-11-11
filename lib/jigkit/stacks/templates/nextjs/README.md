# Next.js overlay

Files `jk new` adds on top of `create-next-app` output. The steps below are code in `lib/jigkit/new.py` (`NEXTJS`); this file explains them. Verified by hand on 2026-11-09:
the generated app with these files and the steps below was approved by `jk done`
(test, typecheck, lint and build executed and passed).

Steps the recipe must perform, in order:

1. `npx -y create-next-app@16.4.5 <name> --ts --tailwind --eslint --app --src-dir --import-alias "@/*" --use-npm --yes --disable-git --no-agent-feedback`
2. `npm install --save-dev --save-exact @types/node@24 vitest@5.1.0 @vitejs/plugin-react@6.3.0 jsdom@31.0.0 @testing-library/react@16.3.3 @testing-library/dom @testing-library/jest-dom@7.0.1`
   (`@types/node@24` is required: create-next-app installs 20, which vitest 5 rejects.)
   Then `npm install --save-dev --save-exact @playwright/test@1.65.0` and `npx playwright install chromium`.
3. Copy the files in this folder.
4. `npm pkg set scripts.test="vitest run" scripts.typecheck="next typegen && tsc --noEmit" scripts.e2e="playwright test"`,
   append `test-results/`, `playwright-report/` and `references/captures/` to `.gitignore`.
5. `git init -b main`, commit, `jk config write-detected --include e2e`, `jk done` must approve.
6. Fill the `{{…}}` fields (site name and description in `src/lib/site.ts`, privacy policy, terms) from the
   owner's answers, then `SITE_URL=<address> jk launch` must approve. Unfilled, `launch` rejects exactly
   the title, description and placeholder findings (verified 2026-11-10); filled, it approves.

Next.js 16 enables Cache Components by default: route segment configs (`export const revalidate`,
`export const dynamic`) fail the build. Use `'use cache'` + `cacheLife()` for cached data and
`<Suspense>` + `await connection()` for per-request data. A full journey example (shop: browse →
product → checkout → order) that `jk done` approved is in `docs/examples/nextjs-shop/`.

This README is not copied into the generated project; `jk new` writes the project's own.
