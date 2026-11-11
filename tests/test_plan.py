"""The start interview: answers in product.md, an environment out, every part graded ready or guided."""
import json
import unittest

from _util import jk, repo, tempdir, write

from jigkit import plan, status

SHOP = """# 동네 빵집 주문
Who: 단골 손님
What: 아침 빵을 미리 주문하고 가게에서 찾아간다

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
- 빵 목록을 본다
- 하나를 고른다
- 결제한다
- 주문 번호를 받는다

## Later
- 정기 구독
"""


def answers(**over):
    base = {"screens": "web", "audience": "public", "accounts": "no", "money": "none", "market": "n/a", "data": "no",
            "realtime": "no", "mail": "no", "background": "no", "scale": "few"}
    base.update(over)
    return base


def parts(env):
    return {e["part"]: e["choice"] for e in env}


class Parse(unittest.TestCase):
    def test_reads_the_persons_words_and_the_fixed_answers(self):
        p = plan.parse_text(SHOP)
        self.assertEqual(p["name"], "동네 빵집 주문")
        self.assertEqual(p["who"], "단골 손님")
        self.assertEqual(p["answers"]["money"], "one-time")
        self.assertEqual(len(p["answers"]), 10)
        self.assertEqual(p["journey"][2], "결제한다")
        self.assertEqual(p["later"], ["정기 구독"])
        self.assertEqual(plan.problems(p), [])

    def test_missing_and_invalid_answers_are_named(self):
        p = plan.parse_text(SHOP.replace("| money | one-time |", "| money | sometimes |").replace("| scale | few |", "")
                            .replace("Who: 단골 손님", "Who:"))
        probs = plan.problems(p)
        self.assertTrue(any(x.startswith("Who:") for x in probs))
        self.assertTrue(any("money: 'sometimes'" in x for x in probs))
        self.assertTrue(any(x == "scale: not answered" for x in probs))
        self.assertEqual(len(probs), 3)

    def test_every_question_has_allowed_answers(self):
        for qid, text, allowed, _ in plan.QUESTIONS:
            self.assertTrue(text.endswith("?"), qid)
            self.assertGreaterEqual(len(allowed), 2, qid)


class Derive(unittest.TestCase):
    def test_a_public_shop_in_korea(self):
        env = plan.derive(answers(accounts="yes", money="one-time", market="kr", data="yes", mail="yes"))
        p = parts(env)
        self.assertEqual(p["app"], "nextjs")
        self.assertEqual(p["hosting"], "vercel")
        self.assertEqual(p["database"], "supabase-postgres")
        self.assertEqual(p["sign-in"], "supabase-auth")
        self.assertEqual(p["payments"], "toss-payments")
        self.assertEqual(p["mail"], "resend")
        self.assertIn("analytics", p)
        self.assertIn("uptime", p)
        self.assertIn("errors", p)
        self.assertIn("backups", p)
        self.assertEqual([e["part"] for e in env if e["status"] == "ready"], ["app"])  # only the recipe we have
        self.assertEqual([e["part"] for e in env if e["status"] == "recipe"], ["database", "sign-in", "payments", "mail"])  # generated, awaiting a real run
        s = plan.summary(env)
        self.assertEqual((s["ready"], s["recipe"], s["guided"]), (1, 4, s["parts"] - 5))

    def test_a_global_subscription_pays_with_stripe(self):
        self.assertEqual(parts(plan.derive(answers(money="subscription", market="global", accounts="yes")))["payments"], "stripe")

    def test_a_plain_public_site_needs_no_database(self):
        p = parts(plan.derive(answers()))
        self.assertEqual(p["app"], "nextjs")
        for part in ("database", "sign-in", "payments", "mail", "backups"):
            self.assertNotIn(part, p)
        self.assertIn("uptime", p)

    def test_an_invited_tool_gets_no_search_or_uptime_parts(self):
        p = parts(plan.derive(answers(audience="invited", accounts="yes", data="yes")))
        self.assertNotIn("analytics", p)
        self.assertNotIn("uptime", p)
        self.assertIn("database", p)

    def test_a_phone_app_and_a_bot_are_guided_not_bent_into_a_website(self):
        app = parts(plan.derive(answers(screens="mobile", accounts="yes", data="yes")))
        self.assertEqual(app["app"], "expo")
        bot = plan.derive(answers(screens="none", background="yes", audience="invited"))
        self.assertEqual(parts(bot)["app"], "python-script")
        for env in (plan.derive(answers(screens="mobile")), bot):
            self.assertTrue(all(e["status"] == "guided" for e in env))
            self.assertGreater(plan.summary(env)["guided"], 0)

    def test_an_api_for_other_programs(self):
        p = parts(plan.derive(answers(screens="none", audience="invited", data="yes")))
        self.assertEqual(p["app"], "fastapi")
        self.assertIn("database", p)

    def test_every_part_explains_itself(self):
        for env in (plan.derive(answers(accounts="yes", money="one-time", market="kr", data="yes", mail="yes", realtime="yes", background="yes")),
                    plan.derive(answers(screens="mobile")), plan.derive(answers(screens="none"))):
            for e in env:
                self.assertTrue(e["why"], e)
                self.assertIn(e["status"], ("ready", "recipe", "guided"))


class PlanCommand(unittest.TestCase):
    def test_no_product_file(self):
        d = repo(self)
        code, out = jk(d, "plan")
        self.assertEqual(code, 1)
        self.assertIn("product.md", out)

    def test_finished_interview_prints_the_environment_and_its_grade(self):
        d = repo(self)
        write(d, {"product.md": SHOP})
        code, out = jk(d, "plan")
        self.assertEqual(code, 0, out)
        self.assertIn("✓ app        nextjs", out)
        self.assertIn("◐ database   supabase-postgres", out)
        self.assertIn("◐ payments   toss-payments", out)
        self.assertIn("· hosting    vercel", out)
        self.assertIn("not vouched for until it has", out)
        self.assertIn("UNVERIFIED until a recipe exists", out)
        data = json.loads(jk(d, "--json", "plan")[1])
        self.assertEqual(data["summary"]["ready"], 1)
        self.assertIn("payments:toss-payments", data["summary"]["recipe_parts"])
        self.assertIn("hosting:vercel", data["summary"]["guided_parts"])

    def test_unfinished_interview_says_what_is_missing(self):
        d = repo(self)
        write(d, {"product.md": SHOP.replace("| mail | yes |", "")})
        code, out = jk(d, "plan")
        self.assertEqual(code, 1, out)
        self.assertIn("interview not finished", out)
        self.assertIn("mail: not answered", out)


class StatusKnowsThePlan(unittest.TestCase):
    def test_an_empty_folder_starts_with_the_interview(self):
        import subprocess
        d = tempdir(self)
        subprocess.run(["git", "init", "-q", "-b", "main"], cwd=str(d), check=True)
        step, what, command = status.next_step(status.facts(d))
        self.assertEqual((step, command), ("plan", "/jigkit:plan"))

    def test_an_existing_project_is_not_sent_to_the_interview(self):
        d = repo(self)  # has a commit, no product.md: someone's existing code
        self.assertEqual(status.next_step(status.facts(d))[0], "setup")

    def test_an_unfinished_interview_comes_first_and_is_shown(self):
        d = repo(self)
        write(d, {"product.md": SHOP.replace("| mail | yes |", "")})
        self.assertEqual(status.next_step(status.facts(d))[0], "plan")
        code, out = jk(d, "status")
        self.assertIn("! plan       동네 빵집 주문 · 1 answer(s) missing", out)
        write(d, {"product.md": SHOP})
        code, out = jk(d, "status")
        self.assertIn("✓ plan       동네 빵집 주문 · 1 ready, ", out)

    def test_a_finished_interview_in_an_empty_folder_asks_for_the_project_to_be_created(self):
        import subprocess
        d = tempdir(self)
        subprocess.run(["git", "init", "-q", "-b", "main"], cwd=str(d), check=True)
        write(d, {"product.md": SHOP})
        step, what, command = status.next_step(status.facts(d))
        self.assertEqual((step, command), ("new", "/jigkit:new"))
        write(d, {"product.md": SHOP.replace("| screens | web |", "| screens | mobile |")})
        step, what, command = status.next_step(status.facts(d))
        self.assertEqual((step, command), ("new", None))
        self.assertIn("guided", what)


if __name__ == "__main__":
    unittest.main()
