"""A rejection that repeats becomes a rule candidate — code groups, the person decides."""
import json
import unittest

from _util import PY_FAIL, PY_OK, config, jk, repo, tempdir, write

from jigkit import lessons


def rejected(ts, reasons, weakened=None):
    return {"kind": "done", "verdict": "rejected", "ts": ts, "reasons": reasons, "weakened": weakened or []}


class Keys(unittest.TestCase):
    def test_same_cause_same_key_whatever_the_exit_code(self):
        a = rejected("2026-01-01T00:00:00+00:00", ["test failed (exit 1)"])
        b = rejected("2026-01-02T00:00:00+00:00", ["test failed (exit 2)"])
        self.assertEqual(lessons.keys_of(a), lessons.keys_of(b), ["check:test:failed"])
        self.assertEqual(lessons.keys_of(rejected("t", ["lint timed out"])), ["check:lint:timed-out"])

    def test_test_tampering_keys(self):
        made_green = rejected("t", ["the tests as they were fail on the new code — the test changes made it green; confirm with a reason if intended"])
        self.assertEqual(lessons.keys_of(made_green), ["tests:made-green"])
        weak = rejected("t", ["tests weakened in 2 file(s) — confirm with a reason if intended"],
                        [{"file": "a.test.js", "kind": "added-skip"}, {"file": "b.test.js", "kind": "removed-assert"},
                         {"file": "c.test.js", "kind": "changed-expectation", "severity": "notice"}])
        self.assertEqual(lessons.keys_of(weak), ["tests:weakened:added-skip", "tests:weakened:removed-assert"])

    def test_only_rejected_done_records_count(self):
        self.assertEqual(lessons.keys_of({"kind": "done", "verdict": "approved", "reasons": ["3 check(s) executed and passed"]}), [])
        self.assertEqual(lessons.keys_of({"kind": "fix", "reasons": ["test failed (exit 1)"]}), [])


class Candidates(unittest.TestCase):
    def test_twice_is_a_candidate_once_is_not(self):
        recs = [rejected("2026-01-01T00:00:00+00:00", ["test failed (exit 1)"]),
                rejected("2026-01-02T00:00:00+00:00", ["lint failed (exit 1)"]),
                rejected("2026-01-03T00:00:00+00:00", ["test failed (exit 1)"])]
        cands = lessons.candidates(recs)
        self.assertEqual([c["key"] for c in cands], ["check:test:failed"])
        self.assertEqual((cands[0]["count"], cands[0]["first"][:10], cands[0]["last"][:10]), (2, "2026-01-01", "2026-01-03"))
        self.assertIn("test", cands[0]["suggestion"])
        self.assertEqual([c["key"] for c in lessons.candidates(recs, minimum=1)], ["check:test:failed", "check:lint:failed"])

    def test_a_decided_candidate_is_not_shown_again(self):
        d = tempdir(self)
        recs = [rejected("t1", ["test failed (exit 1)"]), rejected("t2", ["test failed (exit 1)"])]
        self.assertEqual(len(lessons.candidates(recs, lessons.read_decisions(d))), 1)
        lessons.decide(d, "check:test:failed", "promoted", "run the tests before saying done", "t3")
        self.assertEqual(lessons.candidates(recs, lessons.read_decisions(d)), [])
        self.assertEqual(json.loads((d / ".jigkit" / "lessons.json").read_text(encoding="utf-8"))[0]["outcome"], "promoted")
        with self.assertRaises(ValueError):
            lessons.decide(d, "k", "maybe", "", "t")


class LessonsCommand(unittest.TestCase):
    def test_second_rejection_for_the_same_reason_is_announced_in_done(self):
        d = repo(self)
        config(d, [{"name": "test", "run": PY_FAIL}])
        write(d, {"app.py": "x = 1\n"})
        code, out = jk(d, "done")
        self.assertEqual(code, 1, out)
        self.assertNotIn("lesson:", out)  # the first time is an accident
        write(d, {"app.py": "x = 2\n"})
        code, out = jk(d, "done")
        self.assertEqual(code, 1, out)
        self.assertIn("lesson: check:test:failed rejected ×2", out)  # the second time is a pattern
        code, out = jk(d, "lessons")
        self.assertEqual(code, 0, out)
        self.assertIn("check:test:failed", out)
        self.assertIn("--decide", out)
        code, out = jk(d, "lessons", "--decide", "check:test:failed", "--as", "promoted", "--text", "tests run before done")
        self.assertEqual(code, 0, out)
        self.assertIn("recorded", out)
        code, out = jk(d, "lessons")
        self.assertIn("nothing to turn into a rule yet", out)
        code, out = jk(d, "--json", "lessons")
        self.assertEqual(json.loads(out), [])

    def test_approvals_never_make_candidates(self):
        d = repo(self)
        config(d, [{"name": "test", "run": PY_OK}])
        for i in range(3):
            write(d, {"app.py": f"x = {i}\n"})
            self.assertEqual(jk(d, "done")[0], 0)
        self.assertIn("nothing to turn into a rule yet", jk(d, "lessons")[1])


if __name__ == "__main__":
    unittest.main()


class DoctorHistoryLine(unittest.TestCase):
    def test_doctor_summarises_the_week_and_flags_pending_lessons(self):
        from datetime import datetime, timedelta, timezone
        from jigkit import doctor, history
        d = repo(self)
        config(d, [{"name": "test", "run": PY_OK}])
        items = {i["name"]: i for i in doctor.run(str(d))}
        self.assertNotIn("history", items)  # nothing recorded yet: no line
        old = (datetime.now(timezone.utc) - timedelta(days=30)).isoformat(timespec="seconds")
        history.append(d, {"kind": "done", "verdict": "rejected", "reasons": ["test failed (exit 1)"], "claimed_done": True})
        history.append(d, {"kind": "done", "verdict": "rejected", "reasons": ["test failed (exit 1)"]})
        history.append(d, {"kind": "done", "verdict": "approved", "reasons": ["1 check(s) executed and passed"]})
        self.assertEqual(len(doctor.week([{"ts": old}, {"ts": datetime.now(timezone.utc).isoformat()}])), 1)
        items = {i["name"]: i for i in doctor.run(str(d))}
        h = items["history"]
        self.assertEqual(h["status"], "warn")
        self.assertIn("done ×3", h["detail"])
        self.assertIn("rejected 2", h["detail"])
        self.assertIn("said finished but not approved 1", h["detail"])
        self.assertIn("rules waiting for a decision 1", h["detail"])
        self.assertIn("jk lessons", h["fix"])
        lessons.decide(d, "check:test:failed", "dismissed", "flaky, tracked", "t")
        self.assertEqual({i["name"]: i for i in doctor.run(str(d))}["history"]["status"], "ok")
