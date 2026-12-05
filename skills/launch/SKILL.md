---
name: launch
description: Launch readiness check — builds and starts the site, then checks what people, search engines and link previews will see — page titles and descriptions, share preview image, sitemap, robots.txt, 404 page, icon, security headers, privacy policy and terms — and returns approved / rejected. Use for "/jigkit:launch", "is it ready to launch?", "what do I need before going live?", "SEO", "check my site before release", "출시 준비", and after deploying to check the live address.
---

# launch — what a site needs before real people see it

The person may not be a developer. Explain every problem in plain words, in their language, using the `why` line; do not show jargon without explaining it.

Run from the project folder (`python` if `python3` is not found):

```
python3 "${CLAUDE_PLUGIN_ROOT}/lib/jk.py" launch
```

It builds the site, starts it on a free port, reads it like a search engine would, and stops it. A live site: add `--url https://the-address` (this also checks that the secure-connection header HSTS is sent). Exit code: 0 approved, 1 rejected, 2 the site did not answer, 3 no way to start the site (ask for its address, or set `"launch": {"build": "…", "start": "… {port}"}` in `.jigkit/config.json`).

## After the run

1. **APPROVED** — say it is ready for launch **from the checks' point of view only**, and repeat the `not checked:` line in the user's words: nobody has looked at how the pages look, load or behave. Mention any `~` lines as optional improvements.
2. **REJECTED** — list each `✗` line as one short sentence: what is missing and why it matters (from `why`). Then offer to fix them all, and do it:
   - Titles, descriptions, share previews: one title and description per public page. In a jigkit Next.js project use `pageMetadata()` from `src/lib/site.ts`; site name, description and address live in `site`.
   - Sitemap and robots: `src/app/sitemap.ts` lists every public page; pages that belong to one visitor (checkout, account, orders) use `privateMetadata()` and go in `disallow` in `src/app/robots.ts`.
   - Security headers: `headers()` in `next.config.ts`.
   - `→ site-url` (a line starting with `→`, not `✗`): the site has no public address yet because it is not online. This does not block and there is nothing to fix now — say in one sentence that the address is created when the site goes online and is checked then. Do not ask the person for a domain. Only on a live address (`--url`) is `✗ site-url` a real problem: the address was not set where the site is hosted.
   - Privacy policy and terms: **never invent facts.** Ask the person, one question at a time, for each `{{…}}` (legal name, what personal data is collected and why, how long it is kept, which services receive it, contact, cookies). Write their answers into the page. You may suggest plain wording, but names, data items, periods and contacts come from them. Say that this is a structure, not legal advice.
3. Run `launch` again until APPROVED, then run `/jigkit:done` so tests still pass.

## Rules

- **Do not make a check pass by hiding pages:** never remove a public page from the sitemap, add `noindex`, or disallow it in robots.txt to get rid of a finding. Only pages that belong to one visitor may be private — say which and why.
- Do not weaken or delete tests while fixing.
- Deploying is a separate step that the person approves. After a deploy, offer `launch --url <live address>`.

## Then show the map

When this step ends — finished or not — run `python3 "${CLAUDE_PLUGIN_ROOT}/lib/jk.py" status` and show its map the way `/jigkit:start` does, so the person sees where they now stand on the whole path.
