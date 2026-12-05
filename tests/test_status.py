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



def marks(f):
    """The map as one string of marks: ✓ done, ▶ here, · still ahead."""
    return "".join({"done": "✓", "here": "▶", "todo": "·"}[s["state"]] for s in status.stage_map(f))


class Map(unittest.TestCase):
    """A person is shown the whole path before the next step: every stage, in order, and where they are."""

    def test_the_whole_path_is_shown_with_exactly_one_here(self):
        d = repo(self)
        self.assertEqual(marks(status.facts(d)), "▶······")  # nothing yet: seven stages, standing on the first
        write(d, {"product.md": "x"})  # a plan file that is not filled in is still stage one
        self.assertEqual(marks(status.facts(d))[0], "▶")
        (d / "product.md").unlink()
        web(d, [{"name": "test", "run": PY_OK}])
        self.assertEqual(marks(status.facts(d)), "✓✓▶····")  # a project that exists has decided what to make
        write(d, {"journeys/first-visit.md": JOURNEY, "src/app/page.tsx": "export default function P() { return <main>first-visit.home</main> }\n"})
        self.assertEqual(marks(status.facts(d)), "✓✓✓▶···")
        write(d, {"references/first-visit.md": REFS})
        self.assertEqual(marks(status.facts(d)), "✓✓✓✓▶··")  # an unchecked change does not move the person back
        git(d, "add", "-A")
        git(d, "commit", "-qm", "work")
        history.append(d, {"kind": "launch", "verdict": "rejected"})
        self.assertEqual(marks(status.facts(d)), "✓✓✓✓▶··")
        history.append(d, {"kind": "launch", "verdict": "approved"})
        self.assertEqual(marks(status.facts(d)), "✓✓✓✓✓▶·")
        history.append(d, {"kind": "deploy", "verdict": "approved", "url": "https://shop.example"})
        f = status.facts(d)
        self.assertEqual(marks(f), "✓✓✓✓✓✓▶")  # running is never finished
        self.assertIn("https://shop.example", status.stage_map(f)[5]["note"])

    def test_every_stage_says_what_it_is_in_words_a_newcomer_knows(self):
        stages = status.stage_map(status.facts(repo(self)))
        self.assertEqual([s["n"] for s in stages], [1, 2, 3, 4, 5, 6, 7])
        jargon = ("deploy", "lint", "typecheck", "e2e", "journey", "config", "commit", "recipe", "stack", "repo")
        for s in stages:
            self.assertTrue(s["title"] and s["about"], s)
            for word in jargon:
                self.assertNotIn(word, (s["title"] + " " + s["about"]).lower(), s)

    def test_something_without_screens_has_a_shorter_path(self):
        d = repo(self, {"pyproject.toml": "[project]\nname = 'x'\n"})
        config(d, [{"name": "test", "run": PY_OK}])
        self.assertEqual(marks(status.facts(d)), "✓✓▶")

    def test_an_empty_folder_that_is_not_a_git_repository_is_where_a_newcomer_starts(self):
        """The front door answered "not inside a git repository" in the one place a first-timer stands:
        an empty folder, before anything has been created."""
        from _util import tempdir
        d = tempdir(self)
        code, out = jk(d, "status")
        self.assertEqual(code, 0, out)
        self.assertRegex(out.splitlines()[0], r"step 1 of 7$")
        self.assertIn("/jigkit:plan", out)
        code, out = jk(d, "plan")  # the interview's own command: no product.md yet, but not a crash about git
        self.assertNotIn("git repository", out)
        self.assertIn("product.md", out)

    def test_the_command_prints_the_map_first_and_gives_it_as_data(self):
        d = repo(self)
        web(d, [{"name": "test", "run": PY_OK}])
        code, out = jk(d, "status")
        lines = out.splitlines()
        self.assertRegex(lines[0], r"step 3 of 7$")
        self.assertRegex(out, r"✓ 1\. .+\n\s+✓ 2\. .+\n\s+▶ 3\. .+← you are here")
        self.assertLess(out.index("7. "), out.index("next:"))  # the path, then the one thing to do
        self.assertLess(out.index("next:"), out.index("details:"))  # the developer's view comes last
        code, out = jk(d, "--json", "status")
        self.assertEqual([s["state"] for s in json.loads(out)["map"]].count("here"), 1)


if __name__ == "__main__":
    unittest.main()
