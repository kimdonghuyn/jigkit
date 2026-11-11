"""Screen quality: what a person sees, measured in a real browser at three widths.

`launch` reads what search engines and link previews see. A site can pass every one of those checks
and still look broken on a phone: a headline wrapped over four lines, text running off the edge, grey
on grey, buttons too small for a thumb, a picture that did not load. These are measurable, so they are
measured — nothing here judges whether the design is *good*, only whether it is broken in ways a
person would name first.

The measuring runs in the project's own Playwright (the Next.js recipe installs it), driven by a small
JavaScript program this module writes out; jigkit itself stays standard-library Python. Screenshots
land in `.jigkit/screens/` so the person can look at exactly what was measured.
"""
import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path
from urllib.parse import urlparse

from . import launch

WIDTHS = (1440, 768, 390)
SHOTS_REL = Path(".jigkit") / "screens"

# id → (why it matters, how to fix). Plain words.
EXPLAIN = {
    "headline-lines": ("A headline that wraps over three or more lines reads as a paragraph, not a title.",
                       "Cut words, then give it more width; make it smaller only as a last resort."),
    "overflow": ("The page is wider than the screen, so it scrolls sideways and looks cut off.",
                 "Find the element wider than the screen (a long word, a fixed-width box, an image) and let it shrink."),
    "contrast": ("Text that does not stand out from its background is hard or impossible to read.",
                 "Darken the text or lighten the background until the contrast is at least 4.5 to 1."),
    "small-text": ("Text under 13px cannot be read comfortably, least of all on a phone.",
                   "Use at least 14–16px for anything meant to be read."),
    "tap-target": ("On a phone, a button or link smaller than 44px is easy to miss with a thumb.",
                   "Give buttons and links at least 44px of height (padding counts)."),
    "broken-image": ("An image did not load, so a grey box or nothing shows where a picture should be.",
                     "Fix the image address or replace the file."),
    "margins": ("The left and right edges of the page are not the same distance from the screen edge; the page looks pushed to one side.",
                "Give the page one pair of equal margins and keep every section inside them."),
    "blank-gap": ("A stretch of empty page taller than half a screen looks like something failed to load.",
                  "Close the gap to the normal spacing between sections, or put the missing content there."),
    "reduced-motion": ("With 'reduce motion' turned on (an accessibility setting), some text never appears.",
                       "Show every element by default; only add the animation when motion is allowed."),
    "emoji": ("Emoji used as icons render differently on every device and look unfinished.",
              "Use words, or a real icon drawn for the site."),
    "gradient": ("Gradient backgrounds are the look of generated pages; they date fast.",
                 "Use flat colour, or a photograph."),
    "shadow": ("Drop shadows on things that are not floating make a page look like a template.",
               "Separate surfaces with a step in colour; keep shadows for menus and dialogs."),
}
BLOCK = {"headline-lines", "overflow", "contrast", "tap-target", "broken-image", "reduced-motion"}

PROBE = r"""
const { chromium } = require(process.argv[2]);
const urls = JSON.parse(process.argv[3]), widths = JSON.parse(process.argv[4]), outDir = process.argv[5];
const fs = require('fs'), path = require('path');
const MEASURE = () => {
  const W = innerWidth, H = innerHeight, out = {headlines: [], overflow: 0, contrast: [], small: 0, smallExamples: [], tap: [], broken: [], margins: null, gaps: [], emoji: [], gradient: 0, shadow: 0};
  const vis = (el) => { const r = el.getBoundingClientRect(); const cs = getComputedStyle(el); return r.width > 0 && r.height > 0 && cs.visibility !== 'hidden' && cs.display !== 'none' && +cs.opacity > 0.05; };
  const lum = (rgb) => { const [r, g, b] = rgb.map(v => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); }); return 0.2126 * r + 0.7152 * g + 0.0722 * b; };
  const parse = (c) => { const m = c && c.match(/rgba?\(([^)]+)\)/); if (!m) return null; const p = m[1].split(',').map(Number); return {rgb: p.slice(0, 3), a: p.length > 3 ? p[3] : 1}; };
  const bgOf = (el) => { for (let e = el; e; e = e.parentElement) { const c = parse(getComputedStyle(e).backgroundColor); if (c && c.a > 0.9) return c.rgb; if (getComputedStyle(e).backgroundImage !== 'none') return null; } return [255, 255, 255]; };
  const ratio = (a, b) => { const l1 = lum(a), l2 = lum(b); return (Math.max(l1, l2) + 0.05) / (Math.min(l1, l2) + 0.05); };
  const inCode = (el) => !!el.closest('pre, code, [data-ui]');
  document.scrollingElement.scrollTop = 0;
  out.overflow = Math.max(0, document.documentElement.scrollWidth - W);
  for (const h of document.querySelectorAll('h1, h2, h3')) {
    if (!vis(h)) continue; const cs = getComputedStyle(h); const lh = parseFloat(cs.lineHeight) || parseFloat(cs.fontSize) * 1.2;
    const lines = Math.round(h.getBoundingClientRect().height / lh);
    if (lines >= 3) out.headlines.push({text: h.innerText.trim().slice(0, 60), lines});
  }
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT); const seen = new Set();
  for (let n = walker.nextNode(); n; n = walker.nextNode()) {
    const t = n.nodeValue.trim(); const el = n.parentElement; if (!t || !el || seen.has(el) || !vis(el)) continue; seen.add(el);
    const cs = getComputedStyle(el); const size = parseFloat(cs.fontSize);
    if (/[\u{1F300}-\u{1FAFF}\u{2600}-\u{27BF}]/u.test(t) && !inCode(el)) out.emoji.push(t.slice(0, 30));
    if (size < 13 && t.length > 1) { out.small++; if (out.smallExamples.length < 3) out.smallExamples.push(t.slice(0, 40)); }
    const fg = parse(cs.color), bg = bgOf(el);
    if (fg && bg && fg.a > 0.9 && !inCode(el)) { const r = ratio(fg.rgb, bg); const need = (size >= 24 || (size >= 18.66 && +cs.fontWeight >= 700)) ? 3 : 4.5; if (r < need && out.contrast.length < 5) out.contrast.push({text: t.slice(0, 40), ratio: Math.round(r * 10) / 10, need}); }
  }
  if (W < 600) for (const el of document.querySelectorAll('a, button, [role=button], input, select, [role=tab], [role=radio]')) {
    if (!vis(el) || !(el.innerText || el.value || '').trim()) continue; const r = el.getBoundingClientRect();
    if ((r.height < 44 || r.width < 44) && out.tap.length < 6) out.tap.push({text: (el.innerText || el.value).trim().slice(0, 30), h: Math.round(r.height), w: Math.round(r.width)});
  }
  for (const img of document.images) if (vis(img) && img.complete && img.naturalWidth === 0) out.broken.push(img.getAttribute('src'));
  const blocks = [];
  for (const el of document.querySelectorAll('h1,h2,h3,p,li,a,button,img,svg,video,pre,input,label,figure')) { if (!vis(el)) continue; const r = el.getBoundingClientRect(); if (r.width < 6) continue; blocks.push({l: r.left, r: r.right, t: r.top + scrollY, b: r.bottom + scrollY, w: r.width}); }
  const framed = blocks.filter(b => b.w < W * 0.97 && b.l >= -1 && b.r <= W + 1).map(b => ({l: b.l, r: W - b.r}));
  if (framed.length >= 6) { const q = (a, p) => { const s = [...a].sort((x, y) => x - y); return s[Math.min(s.length - 1, Math.floor(p * s.length))]; }; out.margins = {left: Math.round(q(framed.map(b => b.l), 0.02)), right: Math.round(q(framed.map(b => b.r), 0.02))}; }
  const rows = new Uint8Array(Math.ceil(document.documentElement.scrollHeight / 4));
  for (const b of blocks) for (let y = Math.max(0, Math.floor(b.t / 4)); y < Math.min(rows.length, Math.ceil(b.b / 4)); y++) rows[y] = 1;
  let first = rows.indexOf(1), last = rows.lastIndexOf(1), run = 0;
  for (let y = first; y <= last; y++) { if (rows[y]) { if (run * 4 > H * 0.5) out.gaps.push({at: (y - run) * 4, height: run * 4}); run = 0; } else run++; }
  for (const el of document.querySelectorAll('body *')) { if (!vis(el)) continue; const cs = getComputedStyle(el); if (/gradient/.test(cs.backgroundImage)) out.gradient++; if (cs.boxShadow !== 'none' && !el.closest('[role=dialog],[role=menu],[data-ui]')) out.shadow++; }
  return out;
};
const HIDDEN = () => { const W = innerWidth, H = innerHeight, hidden = []; const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  for (let n = walker.nextNode(); n; n = walker.nextNode()) { const t = n.nodeValue.trim(); const el = n.parentElement; if (!t || !el) continue; const r = el.getBoundingClientRect(); if (r.bottom < 0 || r.top > H || r.width === 0) continue;
    for (let e = el; e && e !== document.body; e = e.parentElement) { const cs = getComputedStyle(e); if (+cs.opacity < 0.05 || cs.visibility === 'hidden') { hidden.push(t.slice(0, 40)); break; } } if (hidden.length >= 5) break; }
  return hidden; };
(async () => {
  const browser = await chromium.launch();
  try {
    for (const url of urls) {
      const slug = (new URL(url).pathname.replace(/\W+/g, '-').replace(/^-|-$/g, '') || 'home');
      for (const width of widths) {
        const ctx = await browser.newContext({viewport: {width, height: width < 600 ? 844 : 900}, reducedMotion: 'no-preference'});
        const page = await ctx.newPage();
        try {
          await page.goto(url, {waitUntil: 'networkidle', timeout: 60000});
          await page.evaluate(async () => { for (let y = 0; y < document.documentElement.scrollHeight; y += 600) { scrollTo(0, y); await new Promise(r => setTimeout(r, 60)); } scrollTo(0, 0); await new Promise(r => setTimeout(r, 400)); });
          const m = await page.evaluate(MEASURE);
          const shot = path.join(outDir, `${slug}-${width}.png`);
          await page.screenshot({path: shot, fullPage: true});
          const rctx = await browser.newContext({viewport: {width, height: width < 600 ? 844 : 900}, reducedMotion: 'reduce'});
          const rp = await rctx.newPage(); await rp.goto(url, {waitUntil: 'networkidle', timeout: 60000}); await rp.waitForTimeout(500);
          m.reducedHidden = await rp.evaluate(HIDDEN); await rctx.close();
          console.log(JSON.stringify({url, width, shot, ok: true, ...m}));
        } catch (e) { console.log(JSON.stringify({url, width, ok: false, error: String(e).slice(0, 300)})); }
        await ctx.close();
      }
    }
  } finally { await browser.close(); }
})();
"""


def playwright_core(root):
    for name in ("playwright-core", "playwright"):
        p = Path(root) / "node_modules" / name
        if (p / "package.json").exists():
            return p
    return None


def findings_from(measures):
    """Measurements from the probe → [{"id","severity","where","detail"}]."""
    out = []

    def add(fid, where, detail=""):
        out.append({"id": fid, "severity": "block" if fid in BLOCK else "warn", "where": where, "detail": detail})

    for m in measures:
        where = f"{urlparse(m['url']).path or '/'} @{m['width']}"
        if not m.get("ok"):
            out.append({"id": "unreachable", "severity": "block", "where": where, "detail": m.get("error", "")[:160]})
            continue
        for h in m["headlines"]:
            add("headline-lines", where, f"“{h['text']}” → {h['lines']} lines")
        if m["overflow"] > 2:
            add("overflow", where, f"{m['overflow']}px wider than the screen")
        for c in m["contrast"]:
            add("contrast", where, f"“{c['text']}” {c['ratio']}:1, needs {c['need']}:1")
        if m["small"]:
            out.append({"id": "small-text", "severity": "block" if m["small"] > 3 else "warn", "where": where,
                        "detail": f"{m['small']} text block(s) under 13px, e.g. “{m['smallExamples'][0] if m['smallExamples'] else ''}”"})
        for t in m["tap"]:
            add("tap-target", where, f"“{t['text']}” {t['w']}×{t['h']}px")
        for src in m["broken"]:
            add("broken-image", where, src or "(no src)")
        mg = m.get("margins")
        if mg and abs(mg["left"] - mg["right"]) >= max(16, m["width"] * 0.04) and max(mg["left"], mg["right"]) >= 28:
            add("margins", where, f"{mg['left']}px left, {mg['right']}px right")
        for g in m["gaps"]:
            add("blank-gap", where, f"{g['height']}px of nothing at {g['at']}px")
        if m.get("reducedHidden"):
            add("reduced-motion", where, "hidden: " + ", ".join(f"“{t}”" for t in m["reducedHidden"][:3]))
        if m["emoji"]:
            add("emoji", where, ", ".join(m["emoji"][:3]))
        if m["gradient"]:
            add("gradient", where, f"{m['gradient']} element(s)")
        if m["shadow"]:
            add("shadow", where, f"{m['shadow']} resting element(s) with a shadow")
    return out


def pages_of(base):
    """Home plus the public pages the sitemap lists — the same set `launch` reads."""
    status, _, xml, _ = launch.fetch(base + "/sitemap.xml")
    site = launch._Site(base)
    urls = [base + "/"]
    if status == 200:
        import xml.etree.ElementTree as ET
        try:
            for e in ET.fromstring(xml).iter():
                if e.tag.endswith("loc") and e.text:
                    site.learn(e.text.strip())
                    u = site.local(e.text.strip())
                    if u.startswith(base) and u not in urls:
                        urls.append(u)
        except ET.ParseError:
            pass
    return urls[:launch.MAX_PAGES]


def run(root, base, widths=WIDTHS, timeout=600):
    """Measure every public page at every width. Returns (measures, problem or None)."""
    root = Path(root)
    core = playwright_core(root)
    node = shutil.which("node")
    if not core or not node:
        return [], ("Playwright is not installed in this project (node_modules/playwright-core) — the Next.js recipe installs it; "
                    "otherwise: npm install --save-dev @playwright/test && npx playwright install chromium")
    shots = root / SHOTS_REL
    shots.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="jigkit-screen-") as tmp:
        probe = Path(tmp) / "probe.js"
        probe.write_text(PROBE, encoding="utf-8")
        p = subprocess.run([node, str(probe), str(core), json.dumps(pages_of(base)), json.dumps(list(widths)), str(shots)],
                           cwd=str(root), capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout,
                           env=dict(os.environ, CI="1"))
    measures = []
    for line in p.stdout.splitlines():
        try:
            measures.append(json.loads(line))
        except ValueError:
            continue
    if not measures:
        return [], "the browser probe produced nothing:\n" + "\n".join((p.stderr or p.stdout).splitlines()[-12:])
    return measures, None
