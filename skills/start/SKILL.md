---
name: start
description: The front door of jigkit — shows the whole path from idea to a running site as a numbered map, where this project stands on it, and the one thing to do next, with the command that does it. Use for "/jigkit:start", "what now?", "where was I?", "what's next?", "is this ready?", "jigkit status", or whenever someone opens a project and does not know which jigkit command to run.
---

# start — where this project is, and what comes next

Run from the project folder (`python` if `python3` is not found):

```
python3 "${CLAUDE_PLUGIN_ROOT}/lib/jk.py" status
```

It reads files and history only; nothing is executed. It works in an empty folder too — that is where a newcomer starts.

The output has three parts, and the person sees them in this order:

1. **The map** — the first line (`<name> — step N of M`) and the numbered stages under it. Show every stage, in the same order, with the same marks (✓ behind, ▶ here, blank ahead), in the user's language. Never shorten it to the current stage: the point is that the person sees how far the whole path is before being asked to take a step. Translate the words; do not add stages, drop stages or rename them into tool names.
2. **`next:`** — the one thing to do now. Say it in plain words, with what the step is for in one sentence, then offer to do it now. If they say yes, run that skill. Do not show the command name as if the person had to type it.
3. **`details:`** — the same state in the tools' words (check names, verdicts). Leave it out unless the person asks for details or is clearly a developer.

The person may not be a developer.

When `next:` names no command, there is no verified step for what the plan asks (for example a phone app). Say that plainly and ask how the person wants to go on; do not create something else in its place.

Never skip a step to make the list look finished.
