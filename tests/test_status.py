"""`status`: the front door reads only, and always names exactly one next step."""
import json
import unittest

from _util import PY_FAIL, PY_OK, config, git, jk, repo, write

from jigkit import history, status


def web(root, checks):
    """A config as `setup` writes it for a Next.js project."""
    write(root, {".jigkit/config.json": json.dumps({"version": 1, "checks": checks, "stacks": ["node", "nextjs"]})})

JOURNEY = ("# First visit\n\n## Steps\n\n| step | screen | the user | done when |\n|---|---|---|---|\n"
           "| home | src/app/page.tsx | reads | leaves |\n")
REFS = "| step | from | link | take | avoid |\n|---|---|---|---|---|\n| home | A | https://a.example | type | - |\n| home | B | https://b.example | layout | - |\n"
# What the journey check wants to see for step `home` of journey `j`: the funnel event in app code and in a test.
WALKED = {"src/app.ts": "track('j.home')\n", "tests/j.test.ts": "it('home', () => { expect(events).toContain('j.home') })\n"}


class NextStep(unittest.TestCase):
    def test_walks_the_path_in_order(self):
        d = repo(self)
        self.assertEqual(status.next_step(status.facts(d))[0], "setup")
        web(d, [{"name": "test", "run": PY_OK}])
        self.assertEqual(status.next_step(status.facts(d))[0], "design")
        write(d, {"journeys/first-visit.md": JOURNEY, "src/app/page.tsx": "export default function P() { return <main>first-visit.home</main> }\n"})
        step, what, _ = status.next_step(status.facts(d))
        self.assertEqual(step, "design")
        self.assertIn("reference", what)
        write(d, {"references/first-visit.md": REFS})
        self.assertEqual(status.next_step(status.facts(d))[0], "done")  # files changed, nothing approved yet
        git(d, "add", "-A")
        git(d, "commit", "-qm", "work")
        self.assertEqual(status.next_step(status.facts(d))[0], "launch")  # nothing changed since the base → no done needed
        history.append(d, {"kind": "launch", "verdict": "rejected"})
        self.assertEqual(status.next_step(status.facts(d))[0], "launch")
        history.append(d, {"kind": "launch", "verdict": "approved"})
        self.assertEqual(status.next_step(status.facts(d))[:1], ("deploy",))  # approved locally: now put it online
        history.append(d, {"kind": "deploy", "verdict": "approved", "url": "https://shop.example"})
        step, what, command = status.next_step(status.facts(d))
        self.assertEqual((step, command), ("live", None))
        self.assertIn("https://shop.example", what)

    def test_an_approval_survives_the_commit_and_a_new_change_asks_again(self):
        d = repo(self)
        web(d, [{"name": "test", "run": PY_OK}])
        write(d, {"journeys/j.md": JOURNEY.replace("src/app/page.tsx", "-"), "references/j.md": REFS, **WALKED})
        self.assertEqual(status.next_step(status.facts(d))[0], "done")
        code, out = jk(d, "done")
        self.assertEqual(code, 0, out)
        self.assertEqual(status.next_step(status.facts(d))[0], "launch")
        git(d, "add", "-A")
        git(d, "commit", "-qm", "work")  # committing the approved change does not undo the approval
        self.assertEqual(status.next_step(status.facts(d))[0], "launch")
        write(d, {"app.py": "x = 1\n"})
        self.assertEqual(status.next_step(status.facts(d))[0], "done")

    def test_a_library_or_tool_has_no_journeys_and_no_launch(self):
        d = repo(self, {"pyproject.toml": "[project]\nname = 'x'\n"})
        config(d, [{"name": "test", "run": PY_OK}])  # no stacks saved → detected: python
        write(d, {"x.py": "x = 1\n"})
        self.assertEqual(status.next_step(status.facts(d))[0], "done")
        jk(d, "done")
        step, what, command = status.next_step(status.facts(d))
        self.assertEqual((step, command), ("live", None))
        self.assertIn("not a web project", what)
        code, out = jk(d, "status")
        self.assertNotIn("journeys", out)
        self.assertNotIn("· launch", out)  # no launch row; the next line may mention there is none

    def test_broken_config_points_back_to_setup(self):
        d = repo(self)
        write(d, {".jigkit/config.json": json.dumps({"checks": [{"name": "test"}]})})
        step, what, command = status.next_step(status.facts(d))
        self.assertEqual((step, command), ("setup", "/jigkit:setup"))


class StatusCommand(unittest.TestCase):
    def test_prints_state_and_next_and_runs_nothing(self):
        d = repo(self)
        config(d, [{"name": "test", "run": PY_FAIL}])  # a check that would fail if it ran
        write(d, {"x.py": "x = 1\n"})
        code, out = jk(d, "status")
        self.assertEqual(code, 0, out)
        self.assertIn("✓ setup", out)
        self.assertIn("next:", out)
        self.assertNotIn("boom", out)
        self.assertEqual(history.read(d), [])
        code, out = jk(d, "--json", "status")
        data = json.loads(out)
        self.assertEqual(data["next"]["step"], "done")  # not a web project: journeys are not asked for
        self.assertEqual(data["next"]["command"], "/jigkit:done")

    def test_last_verdicts_and_changes_are_shown(self):
        d = repo(self)
        web(d, [{"name": "test", "run": PY_FAIL}])
        git(d, "add", "-A")
        git(d, "commit", "-qm", "setup")
        write(d, {"app.py": "x = 1\n"})
        jk(d, "done")
        code, out = jk(d, "status")
        self.assertIn("! done       last: REJECTED", out)
        self.assertIn("1 file(s) changed since", out)
        self.assertIn("· launch     never run", out)


if __name__ == "__main__":
    unittest.main()
