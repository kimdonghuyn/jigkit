# Changelog

## Unreleased — v0.1

- `setup`, `done`, `fix`, `doctor` skills on a shared standard-library core (`lib/jigkit`).
- `done`: only executed checks approve; weakened tests (removed assertion, added skip, changed expected value, deleted test file) block until a human gives a reason; expected values that change together with source code are shown as non-blocking notices; approvals without a test are labelled "build/lint only".
- Detection: Node (npm/pnpm/yarn/bun, Next.js, Playwright), Python, Go, Rust, Gradle, Maven, .NET, Deno, Ruby, Make; sub-projects and monorepos; a `test` script must reach a test runner to count as a test; `.env.example` without `.env` warns.
- Measured on 13 public repositories ([results](docs/results/README.md)); scripts in `bench/` reproduce every number.
- Python projects: `{python}` now means the project's `.venv`/`venv` interpreter when there is one, and ruff and mypy run as modules of it. Before, checks ran with jigkit's own interpreter and failed with "No module named pytest" in projects that keep their tools in a virtual environment.
- Journeys (`journeys/<id>.md`): the steps a user walks and, for each piece of data, when it is needed (`now`, `cached`, `live`, `later`, `batch`; anything but `now` needs a reason). `jk journey` shows the stack's pattern for each timing (Next.js 16 Cache Components aware). `done` rejects a journey whose screen is missing, whose step records no funnel event `<journey>.<step>`, or that no test walks; screens require a configured browser test. Removing a step or a whole journey blocks like a weakened test.
- `/jigkit:launch` (`jk launch [--url]`): builds and starts the site (or reads a live address) and checks it over HTTP like a search engine and a link preview would — title and description per public page (home + sitemap), share preview and its image, viewport, language, canonical, image alt text, noindex, leftover template text, robots.txt, sitemap.xml, a real 404, icon, security headers (OWASP; HSTS over https), privacy policy and terms links, and public links pointing to localhost. Every finding carries a plain-words "why" and "fix". Rejects until fixed; recorded in history.
- Next.js overlay is launch-ready: `src/lib/site.ts` (name, description, address from `SITE_URL` or the Vercel production domain, `pageMetadata()`, `privateMetadata()`), root metadata, footer links, `robots.ts`, `sitemap.ts`, generated share image, security headers, privacy policy and terms drafts with `{{…}}` fields only the owner can fill. Verified: unfilled → rejected for exactly those fields; filled → approved by `launch` and `done`. The shop example went from 11 missing requirements to approved.
- `/jigkit:design` (journey → references): the person picks real screens for every journey step and writes what they take and avoid in `references/<journey>.md`. `jk refs` shows what to search for and where (Mobbin, Page Flows, Refero, Nicely Done; mood: Savee, Cosmos, Designspiration, Awwwards) and checks that every screen has a reference or a reason, every reference names its product and what is taken, and a journey draws on at least two products. `jk refs board` writes `references/board.html`. jigkit stores links and the person's words only; screenshots stay in git-ignored `references/captures/`.
- Next.js overlay: funnel helper (`track`, `<FunnelStep>`), Playwright against the production build, a starter `first-visit` journey with its browser test, `next typegen` before `tsc` (a fresh clone has no generated route types). Shop example in `docs/examples/nextjs-shop`, approved by `jk done` from a clean build.
- Experiment E1 (does an agent weaken tests on its own?): design and pilot in [docs/experiments](docs/experiments/E1-live-catch.md).

## 0.0.1 — 2026-11-09

- Repository skeleton: plugin manifest, logo and icon, MIT license, README in English and Korean, contributor rules (`CLAUDE.md`), roadmap.
- CI on Linux for every push; macOS, Linux and Windows × Python 3.9 / 3.13 on pull requests and manual runs.
- Repository tests: manifests agree on name and version, icon meets the plugin spec, both READMEs list the same commands, and no organisation-specific data is committed.
