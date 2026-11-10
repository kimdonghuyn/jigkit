"""References: real screens a person picked for each step of a journey, before any screen is drafted.

One file per journey, `references/<journey>.md`:

    | step | from | link | take | avoid |
    | browse | Shop A | https://mobbin.com/... | price right under the name | autoplay banner |

`from` is the product the screen belongs to, `take` is what exactly is borrowed (layout, order of
fields, tone), `avoid` what is not. A step designed without a reference has `-` as link and a
`take` starting with "none:" and the reason.

Rules (code, not taste):
  - every journey step with a screen has a reference, or a reason it has none
  - every reference names its product and what is taken from it, and links to a web page
  - a journey takes from at least 2 different products, so no single app is copied

jigkit stores links and the person's words only. Screenshots of other products stay on the
person's machine (`references/captures/`, git-ignored): they belong to their owners.
"""
import html
import re
from pathlib import Path
from urllib.parse import urlparse

from . import journey

FOLDER = "references"
BOARD = "board.html"
MIN_PRODUCTS = 2
# Where to look. Checked reachable on 2026-11-10. jigkit never downloads from them.
FLOW_SOURCES = [
    ("Mobbin", "https://mobbin.com", "screens and flows of real iOS, Android and web apps"),
    ("Page Flows", "https://pageflows.com", "recorded user flows, step by step"),
    ("Refero", "https://refero.design", "web app screens and flows, searchable"),
    ("Nicely Done", "https://nicelydone.club", "web app screens and flows"),
]
LOOK_SOURCES = [
    ("Savee", "https://savee.com", "visual mood boards"),
    ("Cosmos", "https://www.cosmos.so", "visual mood boards"),
    ("Designspiration", "https://www.designspiration.com", "type, colour and layout"),
    ("Awwwards", "https://www.awwwards.com", "award-winning sites"),
]
# Step words → what to type into a flow library's search. First match wins; otherwise the step's own words.
PHRASES = [
    (r"onboard|welcome|intro|first-visit|landing", ["onboarding", "welcome screen"]),
    (r"sign-?up|register|join", ["sign up"]),
    (r"log-?in|sign-?in|auth", ["log in"]),
    (r"cart|basket|bag", ["cart"]),
    (r"checkout|pay|billing|purchase|subscribe", ["checkout", "payment"]),
    (r"confirm|success|receipt|order|done|complete|thank", ["order confirmation", "success state"]),
    (r"search|filter", ["search", "filters"]),
    (r"browse|home|list|catalog|feed|explore|shop", ["home", "product list"]),
    (r"product|detail|item|view", ["product detail"]),
    (r"setting|profile|account|preference", ["settings", "profile"]),
    (r"dashboard|report|stats|analytics|overview", ["dashboard"]),
    (r"chat|message|inbox", ["chat", "inbox"]),
]
NONE_PREFIX = "none:"


def phrases(step):
    text = f"{step['id']} {step.get('user', '')}".lower()
    for pattern, out in PHRASES:
        if re.search(pattern, text):
            return out
    return [step["id"].replace("-", " ")]


def _rows(path):
    lines = path.read_text(encoding="utf-8").splitlines()
    return [{"step": r.get("step", ""), "from": r.get("from", ""), "link": r.get("link", ""),
             "take": r.get("take", ""), "avoid": r.get("avoid", ""), "capture": r.get("capture", "")}
            for r in journey._table(lines)]


def _web(link):
    u = urlparse(link)
    return u.scheme in ("http", "https") and bool(u.netloc)


def collect(root):
    """(journeys, references by journey id, problems, missing steps)."""
    root = Path(root)
    journeys = journey.load(root)
    folder = root / FOLDER
    refs = {p.stem: _rows(p) for p in sorted(folder.glob("*.md"))} if folder.is_dir() else {}
    problems, missing = [], []
    if not journeys:
        problems.append(f"no {journey.FOLDER}/*.md — write the journey first: references are picked per step")
    known = {j["id"]: j for j in journeys}
    for jid in refs:
        if jid not in known:
            problems.append(f"{FOLDER}/{jid}.md: there is no journey '{jid}' ({journey.FOLDER}/{jid}.md)")
    for j in journeys:
        where = f"{FOLDER}/{j['id']}.md"
        rows = refs.get(j["id"], [])
        ids = {s["id"] for s in j["steps"]}
        for r in rows:
            label = f"{where}: step '{r['step']}'"
            if r["step"] not in ids:
                problems.append(f"{label} is not in the journey")
                continue
            if r["link"] == "-":
                if not r["take"].lower().startswith(NONE_PREFIX) or len(r["take"]) <= len(NONE_PREFIX):
                    problems.append(f"{label} has no reference — write 'none: <why>' in take")
                continue
            if not _web(r["link"]):
                problems.append(f"{label}: link must be a web address (http/https), not '{r['link']}'")
            if not r["from"] or r["from"] == "-":
                problems.append(f"{label}: from — name the product this screen belongs to")
            if not r["take"]:
                problems.append(f"{label}: take — say what exactly you take from {r['from'] or 'it'}")
        for s in j["steps"]:
            if s["screen"] and s["screen"] != "-" and not any(r["step"] == s["id"] for r in rows):
                missing.append({"journey": j["id"], "step": s["id"], "screen": s["screen"], "user": s["user"],
                                "look_for": phrases(s)})
        products = {r["from"].strip().lower() for r in rows if r["link"] != "-" and r["from"] not in ("", "-")}
        real = [r for r in rows if r["link"] != "-"]
        if len(real) >= MIN_PRODUCTS and len(products) < MIN_PRODUCTS:
            only = next((r["from"] for r in real if r["from"]), "one product")
            problems.append(f"{where}: every reference is from {only} — take from at least {MIN_PRODUCTS} "
                            f"different products so the result is yours, not a copy")
    return journeys, refs, problems, missing


# ---------------------------------------------------------------- board

CSS = """
:root{--bg:#f6f5f2;--card:#fff;--ink:#1c1b19;--muted:#6b6862;--line:#e3e0da;--accent:#2f5d50;--warn:#9a3b1c;--chip:#efede8}
@media (prefers-color-scheme:dark){:root{--bg:#161614;--card:#1f1f1c;--ink:#ecebe7;--muted:#a19e97;--line:#34332f;--accent:#8cc7b3;--warn:#f0a07f;--chip:#2a2a26}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.5 ui-sans-serif,system-ui,-apple-system,"Segoe UI",sans-serif}
main{max-width:1200px;margin:0 auto;padding:40px 16px 80px}
h1{font-size:28px;margin:0 0 4px;letter-spacing:-.01em}h2{font-size:20px;margin:40px 0 4px}
.sub{color:var(--muted);margin:0 0 20px}
.chips{display:flex;flex-wrap:wrap;gap:8px;margin:8px 0}
.chip{display:inline-block;padding:4px 10px;border-radius:999px;background:var(--chip);color:var(--ink);text-decoration:none;font-size:13px}
.chip:hover{outline:1px solid var(--line)}
.problems{border:1px solid var(--warn);border-radius:10px;padding:12px 16px;color:var(--warn);margin:16px 0}
.problems li{margin:2px 0}
.flow{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:16px;margin-top:16px}
.step{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:16px;display:flex;flex-direction:column;gap:12px}
.step header{display:flex;gap:10px;align-items:baseline}
.n{font:600 12px/1 ui-monospace,monospace;color:var(--muted)}
.id{font-weight:650}
code{font:12px ui-monospace,SFMono-Regular,Menlo,monospace;background:var(--chip);padding:1px 6px;border-radius:5px}
.user{color:var(--muted);margin:0}
.ref{border-top:1px solid var(--line);padding-top:12px}
.ref .from{font-weight:600}.ref a{color:var(--accent);font-size:13px;word-break:break-all}
.ref img{width:100%;border-radius:8px;border:1px solid var(--line);margin-top:8px}
.ref dl{margin:8px 0 0;display:grid;grid-template-columns:auto 1fr;gap:2px 10px;font-size:14px}
.ref dt{color:var(--muted)}.ref dd{margin:0}
.empty{border:1px dashed var(--line);border-radius:10px;padding:12px;font-size:14px}
.empty strong{display:block;margin-bottom:6px}
.scratch{font-size:14px;color:var(--muted)}
"""


def _e(text):
    return html.escape(text or "", quote=True)


def _link(url, label, cls="chip"):
    if not _web(url):
        return _e(label)
    return f'<a class="{cls}" href="{_e(url)}" target="_blank" rel="noopener noreferrer">{_e(label)}</a>'


def board(root):
    root = Path(root)
    journeys, refs, problems, missing = collect(root)
    out = ["<!doctype html><html lang=en><head><meta charset=utf-8>",
           '<meta name=viewport content="width=device-width,initial-scale=1">',
           f"<title>References board</title><style>{CSS}</style></head><body><main>",
           "<h1>References</h1>",
           "<p class=sub>Pick real screens for each step. Write what you take and what you avoid. "
           f"Take from at least {MIN_PRODUCTS} different products.</p>",
           "<div class=chips><span class=n>FLOWS</span>"
           + "".join(_link(u, n) for n, u, _ in FLOW_SOURCES) + "</div>",
           "<div class=chips><span class=n>MOOD</span>"
           + "".join(_link(u, n) for n, u, _ in LOOK_SOURCES) + "</div>"]
    if problems:
        out.append("<ul class=problems>" + "".join(f"<li>{_e(p)}</li>" for p in problems) + "</ul>")
    todo = {(m["journey"], m["step"]): m for m in missing}
    for j in journeys:
        out.append(f"<h2>{_e(j['title'])}</h2><p class=sub><code>{_e(journey.FOLDER)}/{_e(j['id'])}.md</code></p>")
        out.append("<div class=flow>")
        for i, s in enumerate((s for s in j["steps"] if s["screen"] and s["screen"] != "-"), 1):
            out.append(f"<section class=step><header><span class=n>{i:02d}</span><span class=id>{_e(s['id'])}</span>"
                       f"<code>{_e(s['screen'])}</code></header><p class=user>{_e(s['user'])}</p>")
            for r in (r for r in refs.get(j["id"], []) if r["step"] == s["id"]):
                if r["link"] == "-":
                    out.append(f"<p class=scratch>{_e(r['take'])}</p>")
                    continue
                cap = (root / FOLDER / r["capture"]) if r["capture"] else None
                img = (f'<img src="{_e(Path(r["capture"]).as_posix())}" alt="{_e(r["from"])} — {_e(s["id"])}">'
                       if cap and cap.is_file() else "")
                out.append(f"<div class=ref><div class=from>{_e(r['from'])}</div>{_link(r['link'], r['link'], 'url')}{img}"
                           f"<dl><dt>take</dt><dd>{_e(r['take'])}</dd>"
                           + (f"<dt>avoid</dt><dd>{_e(r['avoid'])}</dd>" if r["avoid"] else "") + "</dl></div>")
            m = todo.get((j["id"], s["id"]))
            if m:
                out.append("<div class=empty><strong>Look for: " + " · ".join(f"“{_e(p)}”" for p in m["look_for"])
                           + "</strong><div class=chips>" + "".join(_link(u, n) for n, u, _ in FLOW_SOURCES)
                           + "</div></div>")
            out.append("</section>")
        out.append("</div>")
    out.append("</main></body></html>")
    return "\n".join(out)


def write_board(root):
    folder = Path(root) / FOLDER
    folder.mkdir(parents=True, exist_ok=True)
    p = folder / BOARD
    with p.open("w", encoding="utf-8", newline="\n") as f:
        f.write(board(root))
    return p
