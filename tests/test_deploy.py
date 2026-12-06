"""`deploy`: nothing unverified goes online, the host's settings are listed, the live address is checked."""
import json
import unittest

from _util import PY_OK, config, git, jk, repo, tempdir, write
from test_launch import HEADERS, Server, good_site

from jigkit import deploy, history, status

NEXT = {"version": 1, "checks": [{"name": "test", "run": PY_OK}], "stacks": ["node", "nextjs"], "deploy": "unknown"}


def web_repo(test):
    """A Next.js-looking repository with a GitHub remote (a bare repository standing in for GitHub)."""
    d = repo(test, {"package.json": json.dumps({"scripts": {"test": "vitest run"}, "dependencies": {"next": "16.0.0"}}),
                    ".env.example": "# the database\nDATABASE_URL=\nRESEND_API_KEY=\nexport NEXT_PUBLIC_SITE_NAME=\n",
                    ".nvmrc": "24\n", ".gitignore": ".env.local\n.jigkit/history.jsonl\n"})
    write(d, {".jigkit/config.json": json.dumps(NEXT)})
    git(d, "add", "-A")
    git(d, "commit", "-qm", "setup")
    origin = tempdir(test) / "origin.git"
    git(d, "init", "-q", "--bare", str(origin))
    git(d, "remote", "add", "origin", str(origin))
    git(d, "push", "-q", "-u", "origin", "main")  # upstream set; a push keeps origin/main current
    git(d, "remote", "set-url", "origin", "https://github.com/someone/shop.git")  # what the readiness check reads
    git(d, "remote", "set-url", "--push", "origin", str(origin))
    return d, origin


class Readiness(unittest.TestCase):
    def test_nothing_in_the_way_once_pushed_and_approved(self):
        d, origin = web_repo(self)
        history.append(d, {"kind": "done", "verdict": "approved", "change": None})
        history.append(d, {"kind": "launch", "verdict": "approved"})
        findings, facts = deploy.readiness(d)
        self.assertEqual([x for x in findings if x["severity"] == "block"], [], findings)
        self.assertEqual(facts["repo"], "someone/shop")
        self.assertEqual(facts["env"], ["DATABASE_URL", "RESEND_API_KEY", "NEXT_PUBLIC_SITE_NAME"])

    def test_uncommitted_unpushed_and_unapproved_work_blocks(self):
        d, origin = web_repo(self)
        write(d, {"app.ts": "x\n"})
        ids = {x["id"] for x in deploy.readiness(d)[0] if x["severity"] == "block"}
        self.assertIn("clean", ids)
        self.assertIn("approved", ids)
        git(d, "add", "-A")
        git(d, "commit", "-qm", "work")
        ids = {x["id"] for x in deploy.readiness(d)[0] if x["severity"] == "block"}
        self.assertIn("pushed", ids)
        self.assertNotIn("clean", ids)

    def test_a_committed_secret_file_blocks(self):
        d, origin = web_repo(self)
        write(d, {".env.production": "DATABASE_URL=postgres://real\n"})
        git(d, "add", "-f", ".env.production")
        git(d, "commit", "-qm", "oops")
        git(d, "push", "-q", "origin", "main")
        findings, _ = deploy.readiness(d)
        self.assertTrue(any(x["id"] == "secrets" and ".env.production" in x["detail"] for x in findings), findings)

    def test_no_github_remote_blocks(self):
        d = repo(self)
        config(d, [{"name": "test", "run": PY_OK}])
        ids = {x["id"] for x in deploy.readiness(d)[0]}
        self.assertIn("repository", ids)

    def test_hosting_comes_from_the_plan_then_the_project(self):
        self.assertEqual(deploy.hosting_for(".", {"stacks": ["node", "nextjs"]}, []), "vercel")
        self.assertEqual(deploy.hosting_for(".", {"stacks": ["python"]}, [{"part": "hosting", "choice": "vercel"}]), "vercel")
        self.assertIsNone(deploy.hosting_for(".", {"stacks": ["python"]}, [{"part": "hosting", "choice": "railway"}]))

    def test_steps_name_the_repository_and_the_settings(self):
        d, origin = web_repo(self)
        _, facts = deploy.readiness(d)
        text = "\n".join(s["title"] + " " + s["what"] for s in deploy.steps("vercel", facts))
        self.assertIn("someone/shop", text)
        self.assertIn("DATABASE_URL, RESEND_API_KEY, NEXT_PUBLIC_SITE_NAME", text)
        self.assertIn("Instant Rollback", text)
        for s in deploy.steps("vercel", facts):
            self.assertNotIn("{", s["what"])


class DeployCommand(unittest.TestCase):
    def test_not_ready_then_ready_with_steps(self):
        d, origin = web_repo(self)
        code, out = jk(d, "deploy")
        self.assertEqual(code, 1, out)
        self.assertIn("NOT READY", out)
        self.assertIn("✗ approved", out)
        self.assertIn("✗ launch", out)
        self.assertNotIn("1. Sign in", out)
        history.append(d, {"kind": "done", "verdict": "approved", "change": None})
        history.append(d, {"kind": "launch", "verdict": "approved"})
        code, out = jk(d, "deploy")
        self.assertEqual(code, 0, out)
        self.assertIn("READY ✓", out)
        self.assertIn("1. Sign in to Vercel", out)
        self.assertIn("jigkit does not press Deploy", out)
        data = json.loads(jk(d, "--json", "deploy")[1])
        self.assertEqual(data["hosting"], "vercel")
        self.assertEqual(len(data["steps"]), 7)

    def test_no_guided_host_is_said_plainly(self):
        d = repo(self, {"pyproject.toml": "[project]\nname='x'\n"})
        config(d, [{"name": "test", "run": PY_OK}])
        code, out = jk(d, "deploy")
        self.assertEqual(code, 3)
        self.assertIn("no guided hosting", out)

    def test_the_live_address_is_checked_and_recorded(self):
        d, origin = web_repo(self)
        base = Server(self, good_site(), HEADERS).url
        code, out = jk(d, "deploy", "--url", base)
        self.assertEqual(code, 0, out)
        self.assertIn("APPROVED", out)
        self.assertIn("not checked:", out)
        rec = history.read(d)[-1]
        self.assertEqual((rec["kind"], rec["verdict"], rec["url"]), ("deploy", "approved", base))
        bad = good_site()
        del bad["/robots.txt"]
        base2 = Server(self, bad, HEADERS).url
        code, out = jk(d, "deploy", "--url", base2)
        self.assertEqual(code, 1, out)
        self.assertIn("✗ robots", out)
        code, out = jk(d, "deploy", "--url", "http://127.0.0.1:9", "--no-history")
        self.assertEqual(code, 2)
        self.assertIn("did not answer", out)


class StatusKnowsDeploy(unittest.TestCase):
    def test_after_launch_comes_deploy_then_live(self):
        d, origin = web_repo(self)
        history.append(d, {"kind": "done", "verdict": "approved", "change": None})
        history.append(d, {"kind": "launch", "verdict": "approved"})
        write(d, {"journeys/j.md": "# J\n\n## Steps\n\n| step | screen | the user | done when |\n|---|---|---|---|\n| home | - | reads | leaves |\n",
                  "references/j.md": "| step | from | link | take | avoid |\n|---|---|---|---|---|\n| home | A | https://a.example | type | - |\n| home | B | https://b.example | layout | - |\n",
                  "src/app.ts": "track('j.home')\n", "tests/j.test.ts": "it('home', () => { expect(e).toContain('j.home') })\n"})
        git(d, "add", "-A")
        git(d, "commit", "-qm", "journey")
        git(d, "push", "-q", "origin", "main")
        f = status.facts(d)
        self.assertEqual(status.next_step(f)[0], "deploy")
        history.append(d, {"kind": "deploy", "verdict": "rejected", "url": "https://shop.example"})
        self.assertEqual(status.next_step(status.facts(d))[0], "deploy")
        history.append(d, {"kind": "deploy", "verdict": "approved", "url": "https://shop.example"})
        step, what, command = status.next_step(status.facts(d))
        self.assertEqual((step, command), ("live", None))
        self.assertIn("https://shop.example", what)
        self.assertIn("✓ deploy", jk(d, "status")[1])


if __name__ == "__main__":
    unittest.main()


class JourneysOnTheLiveSite(unittest.TestCase):
    """After going online the same browser tests walk the live address; the second failure in a row stops."""

    E2E_SEES_URL = '{python} -c "import os,sys; sys.exit(0 if os.environ.get(\'JIGKIT_URL\') == os.environ.get(\'PLAYWRIGHT_BASE_URL\') and os.environ.get(\'JIGKIT_URL\', \'\').startswith(\'http\') else 1)"'
    E2E_FAILS = '{python} -c "import sys; print(\'step checkout: button not found\'); sys.exit(1)"'

    def live(self, e2e_run):
        server = Server(self, good_site())
        d, _ = web_repo(self)
        write(d, {".jigkit/config.json": json.dumps({**NEXT, "checks": [{"name": "test", "run": PY_OK}, {"name": "e2e", "run": e2e_run}]})})
        return d, server.url

    def test_journeys_get_the_live_address_and_approve(self):
        d, url = self.live(self.E2E_SEES_URL)
        code, out = jk(d, "deploy", "--url", url)
        self.assertEqual(code, 0, out)
        self.assertIn("1 journey check(s)", out)
        self.assertIn("journey check(s) walked it", out)
        rec = history.read(d)[-1]
        self.assertEqual((rec["kind"], rec["verdict"], rec["journeys"][0]["exit"]), ("deploy", "approved", 0))

    def test_a_failing_journey_rejects_and_the_second_time_stops(self):
        d, url = self.live(self.E2E_FAILS)
        code, out = jk(d, "deploy", "--url", url)
        self.assertEqual(code, 1, out)
        self.assertIn("journey", out)
        self.assertIn("button not found", out)
        self.assertNotIn("journey-repeat", out)
        code, out = jk(d, "deploy", "--url", url)
        self.assertEqual(code, 1, out)
        self.assertIn("journey-repeat", out)
        self.assertIn("twice in a row", out)
        ids = [x["id"] for x in history.read(d)[-1]["findings"]]
        self.assertEqual(ids.count("journey"), 1)
        self.assertIn("journey-repeat", ids)

    def test_without_a_browser_check_nothing_walks_and_the_approval_says_so(self):
        server = Server(self, good_site())
        d, _ = web_repo(self)
        code, out = jk(d, "deploy", "--url", server.url, "--no-history")
        self.assertEqual(code, 0, out)
        self.assertIn("nothing walked it", out)
