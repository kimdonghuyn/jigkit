# Next.js overlay (work in progress)

Files `jigkit new nextjs` adds on top of `create-next-app` output. Verified by hand on 2026-11-09:
the generated app with these files and the steps below was approved by `jk done`
(test, typecheck, lint and build executed and passed).

Steps the recipe must perform, in order:

1. `npx -y create-next-app@16.4.5 <name> --ts --tailwind --eslint --app --src-dir --import-alias "@/*" --use-npm --yes --disable-git --no-agent-feedback`
2. `npm install --save-dev --save-exact @types/node@24 vitest@5.1.0 @vitejs/plugin-react@6.3.0 jsdom@31.0.0 @testing-library/react@16.3.3 @testing-library/dom @testing-library/jest-dom@7.0.1`
   (`@types/node@24` is required: create-next-app installs 20, which vitest 5 rejects.)
3. Copy the files in this folder.
4. `npm pkg set scripts.test="vitest run" scripts.typecheck="tsc --noEmit"`
5. `git init -b main`, commit, `jk config write-detected`, `jk done` must approve.

Not yet wired into code: see `docs/HANDOFF.ko.md`.
