---
name: start
description: The front door of jigkit — shows where this project stands (set up? journeys? last check? launch-ready?) and the one thing to do next, with the command that does it. Use for "/jigkit:start", "what now?", "where was I?", "what's next?", "is this ready?", "jigkit status", or whenever someone opens a project and does not know which jigkit command to run.
---

# start — where this project is, and what comes next

Run from the project folder (`python` if `python3` is not found):

```
python3 "${CLAUDE_PLUGIN_ROOT}/lib/jk.py" status
```

It reads files and history only; nothing is executed. Show the lines as printed, then explain the `next:` line in the user's language, in plain words — the person may not be a developer. Say what the step is for in one sentence, then offer to do it now. If they say yes, run that skill.

When the next step says something is **not built yet** (the start interview, project creation, deployment guidance), say so plainly and do the nearest thing that exists:

- No project yet: ask what they want to make and for whom, then create a Next.js project with `npx create-next-app@latest` and the files from `${CLAUDE_PLUGIN_ROOT}/lib/jigkit/stacks/templates/nextjs/` on top, run `/jigkit:setup`, and come back here.
- Deployment: explain that the site is checked but not online, and that putting it online is a separate step the person approves (Vercel: connect the GitHub repository; the production domain becomes the site address).

Never skip a step to make the list look finished.
