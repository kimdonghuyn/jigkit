"""From what a person wants to make to the environment that fits it — without asking them to pick a stack.

`product.md` holds the start interview: who it is for, what it does, and a fixed set of answers that
code can read (QUESTIONS). `derive` turns those answers into an environment: the application stack,
hosting, database, sign-in, payments, mail, analytics, error tracking, uptime, backups — each with a
reason in plain words.

Three grades, and the difference is said out loud:
  ready   — a recipe exists and was generated and approved by `done` and `launch`; jigkit vouches for it
  recipe  — a recipe exists and generates, builds and passes its tests with placeholder keys, but the
            real round trip (real keys, the whole journey) has not been run and recorded yet
  guided  — the right choice as far as the table knows, but no recipe yet: the assistant may set it
            up, and the result is *unverified* until a recipe exists. Every guided choice is recorded
            so the next recipe is chosen from real requests, not guesses.

The table prefers: services a non-developer can operate from a dashboard, a free or cheap tier to
start, an easy way back, and an official generator.
"""
import re
from pathlib import Path

FILE = "product.md"

# id, the question (the assistant asks it in the person's language), allowed answers, meaning
QUESTIONS = [
    ("screens", "Will people use it through screens — a website, a phone app — or does it run without a screen (a bot, an automation, an API for other programs)?",
     ("web", "mobile", "none"), "web: pages in a browser · mobile: an app from an app store · none: no screens"),
    ("audience", "Is it open to anyone who finds it, or only for people you invite?",
     ("public", "invited"), "public: found through search and shared links · invited: a known group"),
    ("accounts", "Do people need to sign in?", ("yes", "no"), ""),
    ("money", "Does money change hands?", ("none", "one-time", "subscription"), "one-time: single purchases · subscription: recurring"),
    ("market", "Where are the people paying mostly — Korea, or elsewhere?", ("kr", "global", "n/a"), "decides the payment provider; n/a when no money"),
    ("data", "Does it keep things people create or enter — orders, posts, bookings, profiles?", ("yes", "no"), ""),
    ("realtime", "Do people need to see each other's actions as they happen — chat, a live game, a shared board?", ("yes", "no"), ""),
    ("mail", "Does it send people email or notifications — confirmations, reminders?", ("yes", "no"), ""),
    ("background", "Does it do work on its own on a schedule — fetch, post, clean up — even when nobody is using it?", ("yes", "no"), ""),
    ("scale", "Roughly how many people in the first months?", ("few", "hundreds", "many"), "few: under 100 · hundreds · many: thousands or more"),
]
ANSWERS = {q[0]: q[2] for q in QUESTIONS}

# What jigkit can generate and has verified end to end. Everything else is guided.
READY_STACKS = {"nextjs"}
# Parts with a recipe that generates and passes its checks, awaiting one recorded real run.
RECIPE_CHOICES = {"supabase-postgres", "supabase-auth", "toss-payments", "resend"}


def parse_text(text):
    """{"name", "who", "what", "answers": {id: value}, "journey": [...], "later": [...]} — strings as written."""
    out = {"name": "", "who": "", "what": "", "answers": {}, "journey": [], "later": []}
    section = None
    for line in text.splitlines():
        if line.startswith("# "):
            out["name"] = line[2:].strip()
            continue
        if line.startswith("## "):
            section = line[3:].strip().lower()
            continue
        m = re.match(r"^(Who|What):\s*(.*)$", line)
        if m and section is None:
            out[m.group(1).lower()] = m.group(2).strip()
        elif section == "answers" and line.strip().startswith("|"):
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if len(cells) >= 2 and cells[0] and not set(cells[0]) <= set("-: ") and cells[0].lower() not in ("question", "id"):
                out["answers"][cells[0].lower()] = cells[1].strip().lower()
        elif section in ("first journey", "later") and line.strip().startswith(("-", "*", "1", "2", "3", "4", "5", "6", "7", "8", "9")):
            key = "journey" if section == "first journey" else "later"
            out[key].append(re.sub(r"^[-*\d.)\s]+", "", line.strip()))
    return out


def load(root):
    p = Path(root) / FILE
    return parse_text(p.read_text(encoding="utf-8")) if p.is_file() else None


def problems(product):
    """What is still missing or not an allowed answer — the interview is not finished until this is empty."""
    out = []
    if not product["who"]:
        out.append("Who: — who is this for?")
    if not product["what"]:
        out.append("What: — in one sentence, what does it do?")
    for qid, _, allowed, _ in QUESTIONS:
        v = product["answers"].get(qid)
        if v is None:
            out.append(f"{qid}: not answered")
        elif v not in allowed:
            out.append(f"{qid}: '{v}' is not one of {', '.join(allowed)}")
    if not product["journey"]:
        out.append("First journey: — the steps a person walks the first time, one per line")
    return out


def derive(answers):
    """The environment for these answers: [{"part", "choice", "why", "status"}]. `status` is ready or guided."""
    a = answers
    env = []

    def pick(part, choice, why, ready=False):
        status = "ready" if ready else "recipe" if choice in RECIPE_CHOICES else "guided"
        env.append({"part": part, "choice": choice, "why": why, "status": status})

    screens, public = a.get("screens"), a.get("audience") == "public"
    needs_db = a.get("data") == "yes" or a.get("accounts") == "yes" or a.get("money") not in (None, "none")
    if screens == "web":
        if a.get("realtime") == "yes":
            pick("app", "nextjs", "a website; live updates go through a managed realtime channel (below)", ready=True)
        else:
            pick("app", "nextjs", "a website: official generator, tests, journeys and the launch check are ready", ready=True)
        pick("hosting", "vercel", "connects to the repository, previews every change, one-click rollback, free tier")
    elif screens == "mobile":
        pick("app", "expo", "an app-store app from one JavaScript codebase; official generator (create-expo-app)")
        pick("hosting", "eas", "Expo's build and store submission service; no servers to run")
    elif screens == "none" and a.get("background") == "yes":
        pick("app", "python-script", "a scheduled job with no screens: a Python script is the smallest thing that runs on its own")
        pick("hosting", "github-actions-schedule", "runs on a schedule for free from the repository; logs kept per run")
    elif screens == "none":
        pick("app", "fastapi", "an API for other programs: FastAPI with an official test client")
        pick("hosting", "railway", "runs a service from the repository with a dashboard, logs and rollback")
    if needs_db:
        pick("database", "supabase-postgres",
             "a managed Postgres with a dashboard a non-developer can open; sign-in and file storage come from the same place")
        pick("backups", "supabase-backups", "daily backups on the paid plan; on the free plan jigkit schedules its own export — "
                                             "say which before launch")
    if a.get("accounts") == "yes":
        pick("sign-in", "supabase-auth", "email link and social sign-in managed in the same dashboard as the data")
    if a.get("money") in ("one-time", "subscription"):
        if a.get("market") == "kr":
            pick("payments", "toss-payments", "Korean cards, bank transfer and easy pay; test keys for development")
        else:
            pick("payments", "stripe", "cards worldwide; subscriptions built in; test keys for development")
    if a.get("mail") == "yes":
        pick("mail", "resend", "transactional email with a free tier; a sending domain is set up once at launch")
    if a.get("realtime") == "yes":
        pick("realtime", "supabase-realtime" if needs_db else "pusher", "pushes changes to everyone watching without running your own socket server")
    if public and screens == "web":
        pick("analytics", "vercel-analytics", "page views and the funnel events jigkit's journeys already record; no cookie banner needed")
        pick("uptime", "betterstack-uptime", "pings the live address and alerts you when it is down; free tier")
    if screens in ("web", "mobile", "none"):
        pick("errors", "sentry", "collects crashes and errors with the exact line; free tier; `fix` reads them")
    if a.get("background") == "yes" and screens == "web":
        pick("jobs", "vercel-cron", "scheduled work next to the site; no extra service")
    return env


def summary(env):
    ready = [e for e in env if e["status"] == "ready"]
    recipe = [e for e in env if e["status"] == "recipe"]
    guided = [e for e in env if e["status"] == "guided"]
    return {"parts": len(env), "ready": len(ready), "recipe": len(recipe), "guided": len(guided),
            "guided_parts": [e["part"] + ":" + e["choice"] for e in guided],
            "recipe_parts": [e["part"] + ":" + e["choice"] for e in recipe]}


def report(product, env, missing):
    lines = [f"jigkit plan — {product['name'] or 'untitled'}"]
    if product["who"] or product["what"]:
        lines.append(f"  for: {product['who']}" if product["who"] else "")
        lines.append(f"  what: {product['what']}" if product["what"] else "")
    lines = [l for l in lines if l]
    if missing:
        lines += ["  ✗ interview not finished:"] + [f"      {m}" for m in missing]
        return lines
    for e in env:
        mark = {"ready": "✓", "recipe": "◐"}.get(e["status"], "·")
        lines.append(f"  {mark} {e['part']:<10} {e['choice']:<22} {e['why']}")
    s = summary(env)
    if s["recipe"]:
        lines.append(f"  recipe: {s['recipe']} part(s) are generated with code, tests and a journey, but their real round trip "
                     f"(real keys) has not been run and recorded yet — not vouched for until it has")
    if s["guided"]:
        lines.append(f"  guided: {s['guided']} of {s['parts']} part(s) have no verified recipe yet — the assistant can set them up, "
                     f"and the result stays UNVERIFIED until a recipe exists")
    else:
        lines.append("  every part has a verified recipe")
    return lines
