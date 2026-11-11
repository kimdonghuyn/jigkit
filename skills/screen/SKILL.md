---
name: screen
description: Screen quality check in a real browser at desktop, tablet and phone widths — headlines wrapping over three lines, sideways scrolling, unreadable contrast, text under 13px, buttons too small for a thumb, broken images, uneven margins, blank stretches, text hidden under reduced motion, emoji icons, gradients and resting shadows — with a screenshot of every page at every width. Use for "/jigkit:screen", "does it look right?", "check the design", "how does it look on a phone", "화면 확인", after building or restyling pages and before /jigkit:launch.
---

# screen — what a person sees, measured

`launch` reads what search engines see; this reads what people see. It measures only what can be measured; it does not say whether the design is good.

Run from the project folder (`python` if `python3` is not found):

```
python3 "${CLAUDE_PLUGIN_ROOT}/lib/jk.py" screen
```

It builds and starts the site like `launch` does (or reads a live address with `--url`), opens every public page at 1440, 768 and 390px in the project's own Playwright, measures, and saves a screenshot per page and width to `.jigkit/screens/`. Exit code: 0 approved, 1 rejected, 2 nothing measured, 3 Playwright missing (the Next.js recipe installs it; the output says how to add it otherwise).

## After the run

1. Tell the person where the screenshots are and open them with them (the Read tool shows images): the point of this check is that they *look* at their site at phone width, which most people never do.
2. **REJECTED** — one sentence per `✗` in plain words (the `why` line), then fix the cause in the code: shorten the headline, let the wide element shrink, raise the contrast, enlarge the button, fix the image. Then run again.
3. **`~` lines** are warnings: uneven margins, blank stretches, emoji as icons, gradients, resting shadows. Say what each is; fix them unless the person wants them.
4. **APPROVED** — say that nothing measurable is broken at any width, and that taste is not measured: the screenshots are the thing to judge.

## Rules

- Never make a finding disappear by hiding the element, shrinking text below 13px, or removing the page from the sitemap.
- Reduced-motion findings mean an animation hides content by default; the fix is to show content by default and animate only when motion is allowed.
- The numbers (13px, 44px, 4.5:1, three lines) come from accessibility guidelines and the study behind jigkit's design step; do not loosen them to pass.
