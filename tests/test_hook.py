"""The Stop hook: a turn may not end on changes that `done` rejects, and it never gets in the way otherwise."""
import json
import os
import subprocess
import sys
import unittest

from _util import LIB, PY_FAIL, PY_OK, config, git, repo, tempdir, write

from jigkit import history


class StopHook(unittest.TestCase):
    def setUp(self):
        self.home = tempdir(self)

    def hook(self, root, session="s1", cwd=None):
        """Run the hook as Claude Code does: payload on stdin. Returns (exit code, decision dict or None, stderr)."""
        payload = {"session_id": session, "hook_event_name": "Stop", "cwd": str(cwd or root), "stop_hook_active": False}
        env = dict(os.environ, JIGKIT_HOME=str(self.home))
        r = subprocess.run([sys.executable, str(LIB / "jk.py"), "hook", "stop"], input=json.dumps(payload),
                           capture_output=True, text=True, encoding="utf-8", env=env)
        decision = json.loads(r.stdout) if r.stdout.strip() else None
        return r.returncode, decision, r.stderr

    def test_quiet_when_there_is_nothing_to_check(self):
        d = repo(self)
        self.assertEqual(self.hook(d), (0, None, ""))  # no jigkit config
        config(d, [{"name": "test", "run": PY_FAIL}])
        git(d, "add", "-A")
        git(d, "commit", "-qm", "jigkit setup")
        self.assertEqual(self.hook(d), (0, None, ""))  # no change since the base → nothing runs, nothing blocks
        self.assertEqual(history.read(d), [])

    def test_blocks_a_rejected_change_and_tells_the_model_what_to_do(self):
        d = repo(self)
        config(d, [{"name": "test", "run": PY_FAIL}])
        write(d, {"app.py": "x = 1\n"})
        code, decision, _ = self.hook(d)
        self.assertEqual(code, 0)
        self.assertEqual(decision["decision"], "block")
        self.assertIn("REJECTED", decision["reason"])
        self.assertIn("Do not tell the user the work is done", decision["reason"])
        rec = history.read(d)[-1]
        self.assertEqual((rec["trigger"], rec["claimed_done"], rec["verdict"]), ("stop-hook", True, "rejected"))

    def test_lets_an_approved_change_through_and_does_not_rerun_it(self):
        d = repo(self)
        config(d, [{"name": "test", "run": PY_OK}])
        write(d, {"app.py": "x = 1\n"})
        self.assertEqual(self.hook(d)[1], None)
        self.assertEqual(len(history.read(d)), 1)
        self.assertEqual(self.hook(d)[1], None)
        self.assertEqual(len(history.read(d)), 1)  # same change, already approved: no second run
        write(d, {"app.py": "x = 2\n"})
        self.assertEqual(self.hook(d)[1], None)
        self.assertEqual(len(history.read(d)), 2)  # a new change is checked again

    def test_gives_up_after_three_blocks_in_one_session(self):
        d = repo(self)
        config(d, [{"name": "test", "run": PY_FAIL}])
        write(d, {"app.py": "x = 1\n"})
        for _ in range(3):
            self.assertEqual(self.hook(d)[1]["decision"], "block")
        self.assertIsNone(self.hook(d)[1])
        self.assertEqual(self.hook(d, session="s2")[1]["decision"], "block")  # a new session starts afresh

    def test_projects_do_not_share_a_cache_file(self):
        # Two sessions in two projects stopped at the same time; with one shared file, one of them lost its
        # block count (read, modify, write) and was blocked a fourth time.
        a, b = repo(self), repo(self)
        for d in (a, b):
            config(d, [{"name": "test", "run": PY_FAIL}])
            write(d, {"app.py": "x = 1\n"})
            self.assertEqual(self.hook(d)[1]["decision"], "block")
        files = sorted(p.name for p in (self.home / "stop").glob("*.json"))
        self.assertEqual(len(files), 2)

    def test_runs_in_the_payloads_folder_not_the_hooks(self):
        d = repo(self)
        config(d, [{"name": "test", "run": PY_FAIL}])
        write(d, {"app.py": "x = 1\n"})
        elsewhere = tempdir(self)
        r = subprocess.run([sys.executable, str(LIB / "jk.py"), "hook", "stop"], cwd=str(elsewhere),
                           input=json.dumps({"cwd": str(d), "session_id": "s"}), capture_output=True, text=True,
                           encoding="utf-8", env=dict(os.environ, JIGKIT_HOME=str(self.home)))
        self.assertEqual(json.loads(r.stdout)["decision"], "block")


if __name__ == "__main__":
    unittest.main()
