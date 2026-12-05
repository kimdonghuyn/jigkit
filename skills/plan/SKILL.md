---
name: plan
description: The start interview — from what a person wants to make to the environment that fits it, without asking them to choose a stack. Writes product.md (who, what, ten fixed answers, the first journey) and shows the environment jigkit derives from it, with every part marked ready (verified recipe) or guided (no recipe yet). Use for "/jigkit:plan", "I want to make…", "I have an idea", "what do I need to build this?", "which stack?", and whenever a project has no product.md.
---

# plan — the start interview

The person may not be a developer. You ask, they answer, code decides. Never ask which framework, database or host they want — that is what the table in `${CLAUDE_PLUGIN_ROOT}/lib/jigkit/plan.py` is for.

Run commands from the project folder. Below, `jk <args>` is short for this full command (`python` if `python3` is not found). Always run the full command; do not put it in a shell variable (zsh, the default shell on macOS, will not split it):

```
python3 "${CLAUDE_PLUGIN_ROOT}/lib/jk.py" <args>
```

## 1. Ask

If `product.md` exists, run `jk plan` and go to step 3 — unless the person wants to change an answer.

Otherwise ask, **one question at a time, in the person's language, in their words**:

1. Who is this for, and what should it do for them? (one sentence each)
2. The ten questions in `QUESTIONS` in `plan.py`, in order. Rephrase each for the person; map their answer to one of the allowed values and say back what you understood ("so: people sign in — yes"). If an answer is unclear, ask again; never guess.
3. The first journey: the steps one person walks the first time, from arriving to done. One line per step.
4. What can wait until later (optional).

## 2. Write `product.md`

```
# <name they gave, or a short working name>
Who: <their words>
What: <their words>

## Answers
| question | answer |
|---|---|
| screens | web |
| audience | public |
| accounts | yes |
| money | one-time |
| market | kr |
| data | yes |
| realtime | no |
| mail | yes |
| background | no |
| scale | few |

## First journey
- <step>
- <step>

## Later
- <their words>
```

Run `jk plan`. If it lists `✗ interview not finished`, ask the missing question and write again.

## 3. Show the environment

Show the plan's lines as printed, then explain in plain words what each part is for (one clause each). Then say the grade honestly:

- **every part has a verified recipe** → offer to create the project now (`/jigkit:new`).
- **recipe parts** (◐) → say that jigkit generates these with code, tests and a journey, but has not yet run them against the real service; after `/jigkit:new` the person connects the service (keys, one SQL file) and tries it once.
- **guided parts** → say exactly which parts have no verified recipe. jigkit cannot vouch for them: you may set them up, and the work stays **unverified** until a recipe exists. Ask whether to go ahead on that basis or to start with the verified parts only. Never silently swap a guided choice for a ready one (for example, do not turn a phone app into a website to make the plan look verified).

## Rules

- Answers are the person's. If you suggest one (for example "a shop usually needs sign-in"), say it is a suggestion and let them decide.
- `product.md` is written in the person's language except the table values, which are the allowed English words.
- Do not install or generate anything in this step.

## Then show the map

When this step ends — finished or not — run `python3 "${CLAUDE_PLUGIN_ROOT}/lib/jk.py" status` and show its map the way `/jigkit:start` does, so the person sees where they now stand on the whole path.
