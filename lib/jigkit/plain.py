"""The verdict in plain words, with the answer we recommend.

`done` prints finding ids such as `tests-made-green` for people who read code. The owner of a project
may not. For every way a run can end, this gives two sentences: what happened, and what to do — and
when a decision is the person's (a test change they may have meant), the recommended answer comes
first so they are not left guessing. The assistant translates these into the person's language.
"""
from . import verdict

# finding kind → (what happened, what to do)
WEAKENED = {
    "tests-made-green": ("The tests only pass because the tests were changed, not because the code was fixed: "
                         "the tests as they were still fail on the new code.",
                         "Recommended: put the tests back and have the assistant fix the code. Say yes to the test change "
                         "only if you meant to change what the product does."),
    "removed-assertion": ("A check inside a test was deleted, so the test now proves less than before.",
                          "Recommended: restore the check and fix the code it was catching. Accept only if that behaviour "
                          "was removed on purpose."),
    "added-skip": ("A test was switched off instead of being made to pass.",
                   "Recommended: switch it back on and fix what it reports. Accept only if the test covers something the "
                   "product no longer does."),
    "changed-expectation": ("A test now expects a different result than before.",
                            "If you changed what the product should do, this is fine. If not, the code should be fixed "
                            "to give the old result."),
    "deleted-test-file": ("A whole file of tests was deleted.",
                          "Recommended: bring it back. Accept only if everything it tested was removed from the product."),
    "removed-journey-step": ("A step was removed from a user journey, so the app is no longer checked for it.",
                             "Recommended: put the step back. Accept only if that step really left the product."),
}

# check name (before ':') → (what a failure means, what happens next)
CHECKS = {
    "test": ("A test found the code doing something it should not.",
             "The assistant fixes the code, not the test. Nothing for you to decide."),
    "e2e": ("The browser walk-through of the site did not get through a step.",
            "The assistant fixes the page. Nothing for you to decide."),
    "journey": ("A user journey is missing a screen, an event or a test that walks it.",
                "The assistant completes it. Only say so if the journey itself changed."),
    "build": ("The site could not be built, so it could not be put online.",
              "The assistant fixes the error. Nothing for you to decide."),
    "typecheck": ("The code contradicts itself somewhere (a value used as the wrong kind of thing).",
                  "The assistant fixes it. Nothing for you to decide."),
    "lint": ("The code breaks the project's style and safety rules.",
             "The assistant fixes it. Nothing for you to decide."),
}
CHECK_DEFAULT = ("A check that this project runs did not pass.", "The assistant fixes the cause. Nothing for you to decide.")

UNVERIFIED = ("No check ran, so nothing shows this change works.",
              "Ask for the project to be set up with a test (/jigkit:setup) before trusting it.")
BUILD_ONLY = ("Everything that ran passed, but this project has no test, so only 'it builds' is known.",
              "Fine for now; ask for a test of what was just changed before relying on it.")
APPROVED = ("Every check ran and passed, and the tests were not weakened.", "Nothing to do.")


def lines(result, results, weakened, tested):
    """[(what, next)] for this run: one entry per blocking finding and failing check, else one for the verdict."""
    out = []
    for w in weakened:
        if w.get("severity", "block") == "block" and w["kind"] in WEAKENED:
            out.append(WEAKENED[w["kind"]])
    for r in results:
        if r.get("ran") and (r.get("exit") != 0 or r.get("timed_out")):
            name = r["name"].split(":")[0].split(" ")[0]
            if name == "test" and "(tests as before)" in r["name"]:
                continue  # already explained by tests-made-green
            out.append(CHECKS.get(name, CHECK_DEFAULT))
    seen, uniq = set(), []
    for pair in out:
        if pair not in seen:
            seen.add(pair)
            uniq.append(pair)
    if uniq:
        return uniq
    if result == verdict.UNVERIFIED:
        return [UNVERIFIED]
    if result == verdict.APPROVED and not tested:
        return [BUILD_ONLY]
    if result == verdict.APPROVED:
        return [APPROVED]
    return [CHECK_DEFAULT]
