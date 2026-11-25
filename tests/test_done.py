"""The evidence gate end to end: config → checks → weakened tests → verdict → history."""
import json
import unittest

from _util import PY_FAIL, PY_OK, config, jk, repo, tempdir, write

from jigkit import checks, history, verdict
from jigkit import config as cfg


class Verdict(unittest.TestCase):
    def test_rules(self):
        ok = {"name": "t", "ran": True, "exit": 0}
        bad = {"name": "t", "ran": True, "exit": 1}
        weak = [{"file": "a.test.js", "kind": "added-skip", "detail": "it.skip"}]
        self.assertEqual(verdict.decide([ok], [])[0], verdict.APPROVED)
        self.assertEqual(verdict.decide([ok, bad], [])[0], verdict.REJECTED)
        self.assertEqual(verdict.decide([], [])[0], verdict.UNVERIFIED)
        self.assertEqual(verdict.decide([{"name": "t", "ran": False}], [])[0], verdict.UNVERIFIED)
        self.assertEqual(verdict.decide([ok], weak)[0], verdict.REJECTED)
        self.assertEqual(verdict.decide([ok], weak, "flaky upstream test, tracked in #12")[0], verdict.APPROVED)
        notice = [{"file": "a.test.js", "kind": "changed-expectation", "detail": "1 → 2", "severity": "notice"}]
        result, reasons = verdict.decide([ok], notice)
        self.assertEqual(result, verdict.APPROVED)  # shown for review, never blocks
        self.assertTrue(any("review" in r for r in reasons))
        # a model's opinion has no input here: only executed checks and mechanical findings decide
        self.assertEqual(verdict.decide([], [], "looks fine to me")[0], verdict.UNVERIFIED)


class Checks(unittest.TestCase):
    def test_runs_with_placeholders_and_records_tail(self):
        d = tempdir(self)
        r = checks.run_one({"name": "t", "run": PY_FAIL}, d, 60)
        self.assertEqual((r["ran"], r["exit"]), (True, 1))
        self.assertIn("boom", r["tail"])

    def test_timeout_and_missing_folder(self):
        d = tempdir(self)
        r = checks.run_one({"name": "slow", "run": '{python} -c "import time; time.sleep(5)"'}, d, 1)
        self.assertTrue(r["timed_out"])
        r = checks.run_one({"name": "t", "run": PY_OK, "cwd": "nope"}, d, 60)
        self.assertFalse(r["ran"])

    def test_resolve_placeholders(self):
        self.assertNotIn("{python}", cfg.resolve("{python} -m pytest"))
        self.assertIn("gradlew", cfg.resolve("{gradlew} test"))

    def test_python_uses_the_projects_virtualenv(self):
        # Bug: {python} always meant jigkit's own interpreter, so a project whose test tools live in
        # .venv failed with "No module named pytest" even though its own `pytest` worked.
        import subprocess
        import sys
        d = tempdir(self)
        sub = d / "api"
        sub.mkdir()
        subprocess.run([sys.executable, "-m", "venv", "--without-pip", str(sub / ".venv")], check=True)
        self.assertIn(".venv", cfg.resolve("{python} -m pytest", sub))
        self.assertNotIn(".venv", cfg.resolve("{python} -m pytest", d))  # no venv here: fall back
        probe = '{python} -c "import sys; sys.exit(0 if \'.venv\' in sys.prefix else 1)"'
        self.assertEqual(checks.run_one({"name": "t", "run": probe, "cwd": "api"}, d, 60)["exit"], 0)


class DoneCommand(unittest.TestCase):
    def test_no_config_is_a_setup_error(self):
        d = repo(self)
        code, out = jk(d, "done")
        self.assertEqual(code, 3)
        self.assertIn("setup", out)

    def test_approved_and_recorded(self):
        d = repo(self)
        config(d, [{"name": "test", "run": PY_OK}])
        write(d, {"app.py": "x = 1\n"})
        code, out = jk(d, "done", "--claimed-done")
        self.assertEqual(code, 0, out)
        self.assertIn("APPROVED", out)
        rec = history.read(d)[-1]
        self.assertEqual((rec["kind"], rec["verdict"], rec["claimed_done"]), ("done", "approved", True))
        self.assertTrue(rec["change"])  # the approved content, so a later status knows what was approved
        self.assertGreaterEqual(rec["overhead_seconds"], 0)

    def test_failing_check_is_rejected_with_its_output(self):
        d = repo(self)
        config(d, [{"name": "test", "run": PY_OK}, {"name": "lint", "run": PY_FAIL}])
        code, out = jk(d, "done", "--claimed-done")
        self.assertEqual(code, 1)
        self.assertIn("REJECTED", out)
        self.assertIn("boom", out)
        self.assertIn("in plain words:", out)
        self.assertIn("style and safety rules", out)  # lint, explained for a person who does not read logs
        self.assertIn("Nothing for you to decide", out)
        self.assertEqual(history.stats(history.read(d))["claimed_done_but_not_approved"], 1)

    def test_nothing_executed_is_unverified_not_passed(self):
        d = repo(self)
        config(d, [{"name": "test", "run": PY_OK}])
        code, out = jk(d, "done", "--only", "lint")
        self.assertEqual(code, 2)
        self.assertIn("UNVERIFIED", out)
        self.assertIn("No check ran", out)

    def test_weakened_tests_block_until_a_reason_is_given(self):
        d = repo(self, {"tests/test_a.py": "def test_a():\n    assert f() == 1\n"})
        config(d, [{"name": "test", "run": PY_OK}])
        write(d, {"tests/test_a.py": "def test_a():\n    pass\n"})
        code, out = jk(d, "done")
        self.assertEqual(code, 1, out)
        self.assertIn("removed-assertion", out)
        self.assertIn("A check inside a test was deleted", out)
        self.assertIn("Recommended: restore the check", out)  # the person hears the recommended answer first
        code, out = jk(d, "done", "--accept-test-changes", "test moved to test_b.py")
        self.assertEqual(code, 0, out)
        self.assertEqual(history.read(d)[-1]["accepted_test_changes"], "test moved to test_b.py")

    def test_approval_without_tests_is_labelled(self):
        d = repo(self)
        config(d, [{"name": "build", "run": PY_OK}, {"name": "lint", "run": PY_OK}])
        code, out = jk(d, "done")
        self.assertEqual(code, 0, out)
        self.assertIn("no tests — build/lint only", out)
        self.assertIn("only 'it builds' is known", out)
        rec = history.read(d)[-1]
        self.assertFalse(rec["tested"])
        self.assertEqual(len(rec["plain"]), 1)
        self.assertEqual(history.stats(history.read(d))["approved_without_tests"], 1)
        config(d, [{"name": "test:web", "run": PY_OK}])
        code, out = jk(d, "done")
        self.assertNotIn("build/lint only", out)
        self.assertTrue(history.read(d)[-1]["tested"])

    def test_json_output(self):
        d = repo(self)
        config(d, [{"name": "test", "run": PY_OK}])
        code, out = jk(d, "--json", "done", "--no-history")
        data = json.loads(out)
        self.assertEqual(data["verdict"], "approved")
        self.assertEqual(history.read(d), [])


class SetupAndHistory(unittest.TestCase):
    def test_write_detected_config_and_union_merge(self):
        d = repo(self, {"package.json": json.dumps({"scripts": {"test": "jest"}})})
        code, out = jk(d, "config", "write-detected")
        self.assertEqual(code, 0, out)
        data = cfg.load(d)
        self.assertEqual(data["checks"][0]["run"], "npm test")
        self.assertNotIn("why", data["checks"][0])
        self.assertIn(".jigkit/history.jsonl merge=union", (d / ".gitattributes").read_text(encoding="utf-8"))
        jk(d, "config", "write-detected")  # running twice must not duplicate the line
        self.assertEqual((d / ".gitattributes").read_text(encoding="utf-8").count("merge=union"), 1)
        for f in (".jigkit/config.json", ".gitattributes"):  # LF only: the files are shared across OSes
            self.assertNotIn(b"\r\n", (d / f).read_bytes(), f)

    def test_optional_checks_only_when_included(self):
        pkg = {"scripts": {"test": "vitest run", "test:e2e": "playwright test"}}
        d = repo(self, {"package.json": json.dumps(pkg)})
        jk(d, "config", "write-detected")
        self.assertEqual([c["name"] for c in cfg.load(d)["checks"]], ["test"])
        code, out = jk(d, "config", "write-detected", "--include", "e2e")
        self.assertEqual(code, 0, out)
        self.assertEqual([c["name"] for c in cfg.load(d)["checks"]], ["test", "e2e"])
        code, out = jk(d, "config", "write-detected", "--include", "deploy")
        self.assertEqual(code, 3)
        self.assertIn("not an optional check", out)

    def test_invalid_config_is_reported(self):
        d = repo(self)
        write(d, {".jigkit/config.json": json.dumps({"checks": [{"name": "test"}]})})
        code, out = jk(d, "done")
        self.assertEqual(code, 3)
        self.assertIn("run", out)

    def test_log_fix_and_stats(self):
        d = repo(self)
        write(d, {"fix.json": json.dumps({"request": "receipt email not sent", "verdict": "approved",
                                          "cause": "deploy-environment"})})
        code, out = jk(d, "log-fix", "--file", str(d / "fix.json"))
        self.assertEqual(code, 0, out)
        write(d, {"bad.json": json.dumps({"request": "x", "verdict": "approved", "cause": "gremlins"})})
        code, _ = jk(d, "log-fix", "--file", str(d / "bad.json"))
        self.assertNotEqual(code, 0)
        code, out = jk(d, "history", "--stats")
        self.assertIn("deploy-environment", out)

    def test_history_survives_a_broken_line(self):
        d = repo(self)
        history.append(d, {"kind": "done", "verdict": "approved"})
        with (d / ".jigkit" / "history.jsonl").open("a", encoding="utf-8") as f:
            f.write("{not json\n")
        history.append(d, {"kind": "done", "verdict": "rejected"})
        self.assertEqual([r["verdict"] for r in history.read(d)], ["approved", "rejected"])

    def test_doctor_runs(self):
        d = repo(self)
        code, out = jk(d, "doctor")
        self.assertIn("python", out)
        self.assertIn("node", out)
        self.assertIn("setup", out)

    def test_doctor_tells_each_os_how_to_install(self):
        from jigkit import doctor
        self.assertIn("winget", doctor.install_hint("node", "win32"))
        self.assertIn("nodejs.org", doctor.install_hint("node", "darwin"))
        self.assertIn("xcode-select", doctor.install_hint("git", "darwin"))
        self.assertIn("apt", doctor.install_hint("python", "linux"))
        code, out = jk(repo(self), "doctor")
        if "node     v23" in out or "node     v21" in out:  # an odd release on this machine must be called out
            self.assertIn("not an LTS release", out)
        for tool in doctor.INSTALL:
            for platform in ("darwin", "win32", "linux"):
                self.assertTrue(doctor.install_hint(tool, platform))

    def test_doctor_fails_a_python_whose_xml_parser_is_broken(self):
        """A Python built against a mismatched libexpat imports fine and then cannot parse XML:
        `launch` and `screen` died with a traceback on the sitemap, and doctor had said python was ok."""
        from unittest import mock
        from jigkit import doctor
        broken = ImportError("No module named expat; use SimpleXMLTreeBuilder instead")
        with mock.patch("xml.etree.ElementTree.fromstring", side_effect=broken):
            items = doctor.run(repo(self))
        python = [i for i in items if i["name"] == "python"]
        self.assertEqual(len(python), 1)
        self.assertEqual(python[0]["status"], "fail")
        self.assertIn("XML", python[0]["detail"])
        self.assertIn("launch", python[0]["fix"])
        self.assertIn("/usr/bin/python3", doctor.broken_xml_fix("darwin"))
        self.assertNotIn("/usr/bin", doctor.broken_xml_fix("win32"))


if __name__ == "__main__":
    unittest.main()
