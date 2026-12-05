"""`new`: a recipe is steps that stop at the first failure and name it; the project exists only when the gate approves.

The generator and the installer are replaced here (they need the network and minutes); everything
around them — the overlay, the placeholders, git, the config, the gate — runs for real."""
import json
import unittest

from _util import PY_OK, git, jk, repo, tempdir, write

from jigkit import config, history, new, verdict

PRODUCT = {"name": "동네 빵집 주문", "who": "단골 손님",
           "what": "아침 빵을 미리 주문하고 가게에서 찾아간다. 결제까지 한 번에 끝나고 주문 번호로 찾아간다.",
           "answers": {}, "journey": ["빵 목록을 본다"], "later": []}


def fake_generate(ctx):
    """What create-next-app leaves behind, reduced to what the recipe touches."""
    write(ctx["target"], {
        "package.json": json.dumps({"name": "app", "scripts": {"dev": "next dev", "build": "next build", "lint": "eslint"},
                                    "dependencies": {"next": "16.4.5", "react": "19.0.0"}}),
        ".gitignore": "node_modules\n.next\n",
        "src/app/page.tsx": "export default function Home() { return <main>hi</main> }\n",
        "AGENTS.md": "generated\n",
    })


def fake_install(ctx):
    ctx["notes"].append("install skipped in tests")


def fake_config(ctx):
    """A config whose checks pass without node, so the real gate step runs."""
    config.save(ctx["target"], {"checks": [{"name": "test", "run": PY_OK}, {"name": "e2e", "run": PY_OK}], "stacks": ["node", "nextjs"]})


STEPS = [("preflight", new.folder_check), ("generate", fake_generate), ("overlay", new.overlay), ("install", fake_install),
         ("git", new.git_start), ("config", fake_config), ("gate", new.gate)]


class Recipe(unittest.TestCase):
    def test_creates_overlays_fills_commits_and_is_approved(self):
        d = tempdir(self)
        write(d, {"product.md": "# x\n"})
        report = new.run(d, "nextjs", PRODUCT, steps=STEPS)
        self.assertTrue(report["ok"], report)
        self.assertEqual([s["name"] for s in report["steps"]], [s[0] for s in STEPS])
        pkg = json.loads((d / "package.json").read_text(encoding="utf-8"))
        self.assertEqual(pkg["scripts"]["test"], "vitest run")
        self.assertEqual(pkg["scripts"]["build"], "next build")  # the generator's scripts stay
        self.assertTrue((d / "journeys" / "first-visit.md").exists())
        self.assertTrue((d / "e2e" / "first-visit.spec.ts").exists())
        self.assertTrue((d / ".github" / "workflows" / "ci.yml").exists())
        self.assertFalse((d / "README.md").read_text(encoding="utf-8").startswith("# Next.js overlay"))  # the recipe doc is not shipped
        gi = (d / ".gitignore").read_text(encoding="utf-8")
        self.assertIn("node_modules", gi)
        self.assertIn("playwright-report/", gi)
        site = (d / "src" / "lib" / "site.ts").read_text(encoding="utf-8")
        self.assertIn('name: "동네 빵집 주문"', site)
        self.assertNotIn("{{site name}}", site)
        self.assertNotIn("{{one or two sentences", site)  # `what` fits 50-160 characters, so it is used
        log = git(d, "log", "--format=%s")
        self.assertEqual(log.split("\n")[:2], ["jigkit setup: checks and first approval", "jigkit new: nextjs starter"])
        self.assertEqual(git(d, "status", "--short"), "")  # everything committed, including .jigkit
        rec = history.read(d)[-1]
        self.assertEqual((rec["trigger"], rec["verdict"]), ("new", verdict.APPROVED))

    def test_a_short_what_keeps_the_description_placeholder_for_launch_to_ask(self):
        d = tempdir(self)
        report = new.run(d, "nextjs", {**PRODUCT, "what": "빵 주문"}, steps=STEPS[:3])
        self.assertTrue(report["ok"], report)
        self.assertIn("{{one or two sentences", (d / "src" / "lib" / "site.ts").read_text(encoding="utf-8"))

    def test_stops_at_the_failing_step_and_names_it(self):
        d = tempdir(self)

        def broken_install(ctx):
            raise new.StepError("install failed: npm install\nERESOLVE could not resolve")

        steps = STEPS[:3] + [("install", broken_install)] + STEPS[4:]
        report = new.run(d, "nextjs", PRODUCT, steps=steps)
        self.assertFalse(report["ok"])
        self.assertEqual(report["failed"], "install")
        self.assertEqual([s["name"] for s in report["steps"]], ["preflight", "generate", "overlay", "install"])
        lines = "\n".join(new.report_lines(d, "nextjs", report))
        self.assertIn("FAILED ✗ at install", lines)
        self.assertIn("ERESOLVE", lines)
        self.assertNotIn("see it:", lines)  # nothing to open when it was not created
        self.assertFalse((d / ".git").exists())  # nothing after the failure ran

    def test_the_gate_decides_not_the_recipe(self):
        d = tempdir(self)

        def failing_config(ctx):
            config.save(ctx["target"], {"checks": [{"name": "test", "run": '{python} -c "import sys; sys.exit(1)"'}]})

        report = new.run(d, "nextjs", PRODUCT, steps=STEPS[:5] + [("config", failing_config), ("gate", new.gate)])
        self.assertEqual(report["failed"], "gate")
        self.assertIn("REJECTED", report["steps"][-1]["detail"])
        self.assertEqual(git(d, "log", "--format=%s").strip(), "jigkit new: nextjs starter")  # no "setup" commit

    def test_preflight_refuses_a_folder_with_someone_elses_files(self):
        d = tempdir(self)
        write(d, {"product.md": "# x\n", "notes.txt": "mine\n"})
        report = new.run(d, "nextjs", PRODUCT, steps=STEPS)
        self.assertEqual(report["failed"], "preflight")
        self.assertIn("notes.txt", report["steps"][0]["detail"])

    def test_node_must_be_an_lts_release(self):
        # Node 23.7: jsdom's undici wanted a zlib API that 23.x got only in 23.8; every vitest worker died at start.
        for v, ok in (("v24.3.0", True), ("v22.15.0", True), ("v23.7.0", False), ("v21.0.0", False), ("v20.11.0", False), ("", False)):
            self.assertEqual(new.node_ok(v), ok, v)

    def test_old_npm_is_replaced_by_a_pinned_one_for_the_install(self):
        # npm 10.8.2 (Node 23) crashed on vitest's peer dependencies: "Cannot read properties of null (reading 'edgesOut')".
        self.assertEqual(new.npm_command("10.8.2"), new.NPM_FALLBACK)
        self.assertEqual(new.npm_command("10.9.0"), "npm")
        self.assertEqual(new.npm_command("11.21.2"), "npm")
        self.assertEqual(new.npm_command(""), new.NPM_FALLBACK)

    def test_the_package_is_named_after_the_project_folder(self):
        d = tempdir(self) / "Bakery Orders!"
        d.mkdir()
        report = new.run(d, "nextjs", PRODUCT, steps=STEPS[:3])
        self.assertTrue(report["ok"], report)
        self.assertEqual(json.loads((d / "package.json").read_text(encoding="utf-8"))["name"], "bakery-orders")
        self.assertEqual(new.slug("동네 빵집"), "app")

    def test_only_ready_stacks_have_a_recipe(self):
        d = tempdir(self)
        report = new.run(d, "expo", PRODUCT)
        self.assertEqual(report["failed"], "stack")
        self.assertIn("guided", report["detail"])
        self.assertEqual(sorted(new.RECIPES), ["nextjs"])


class Parts(unittest.TestCase):
    def test_the_supabase_part_is_laid_over_the_app(self):
        d = tempdir(self)
        ran = []

        def recording_install(ctx):
            ran.extend(c.format(npm="npm") for c in list(ctx["recipe"]["install"]) + [new.PARTS[n]["install"] for n in ctx["parts"]])

        steps = STEPS[:3] + [("install", recording_install)]
        write(d, {"product.md": "# x\n"})
        report = new.run(d, "nextjs", PRODUCT, steps=steps, parts=["supabase"])
        self.assertTrue(report["ok"], report)
        self.assertEqual(report["parts"], ["supabase"])
        for rel in ("src/server/supabase.ts", "src/lib/supabase-browser.ts", "src/app/login/page.tsx", "src/app/login/actions.ts",
                    "src/app/auth/callback/route.ts", "src/app/account/page.tsx", "supabase/migrations/0001_profiles.sql",
                    "journeys/sign-in.md", "e2e/sign-in.spec.ts",
                    "src/lib/sign-in-error.ts", "src/lib/sign-in-error.test.ts"):
            self.assertTrue((d / rel).exists(), rel)
        env = (d / ".env.example").read_text(encoding="utf-8")
        self.assertIn("NEXT_PUBLIC_SUPABASE_URL=", env)
        self.assertIn("never the service role key", env)
        self.assertIn('disallow: ["/login", "/account", "/auth/"]', (d / "src/app/robots.ts").read_text(encoding="utf-8"))
        self.assertIn("## Supabase", (d / "CLAUDE.md").read_text(encoding="utf-8"))
        self.assertTrue(any("@supabase/ssr" in c for c in ran), ran)
        self.assertIn("CREATED", "\n".join(new.report_lines(d, "nextjs", report)))
        lines = "\n".join(new.report_lines(d, "nextjs", report))
        self.assertIn("nextjs + supabase", lines)
        # the first thing a newcomer wants is to look at it; accounts for the parts can wait
        self.assertRegex(lines, r"see it: npm run dev\s+→\s+http://localhost:3000")
        self.assertRegex(lines, r"connect later: supabase\b")
        self.assertLess(lines.index("see it:"), lines.index("connect later:"))

    def test_parts_come_from_what_the_plan_chose(self):
        self.assertEqual(new.parts_for([{"part": "database", "choice": "supabase-postgres"}]), ["supabase"])
        self.assertEqual(new.parts_for([{"part": "payments", "choice": "toss-payments"}, {"part": "mail", "choice": "resend"}]), ["toss", "resend"])
        self.assertEqual(sorted(new.PARTS), ["resend", "supabase", "toss"])

    def test_the_toss_and_resend_parts_bring_server_code_with_tests(self):
        d = tempdir(self)
        report = new.run(d, "nextjs", PRODUCT, steps=STEPS[:3], parts=["toss", "resend"])
        self.assertTrue(report["ok"], report)
        for rel in ("src/server/payments.ts", "src/server/payments.test.ts", "src/app/pay/page.tsx", "src/app/pay/PayWidget.tsx",
                    "src/app/pay/success/page.tsx", "journeys/pay.md", "e2e/pay.spec.ts", "src/server/mail.ts", "src/server/mail.test.ts"):
            self.assertTrue((d / rel).exists(), rel)
        env = (d / ".env.example").read_text(encoding="utf-8")
        for key in ("NEXT_PUBLIC_TOSS_CLIENT_KEY", "TOSS_SECRET_KEY", "RESEND_API_KEY", "MAIL_FROM"):
            self.assertIn(key + "=", env)
        self.assertIn('disallow: ["/pay"]', (d / "src/app/robots.ts").read_text(encoding="utf-8"))
        rules = (d / "CLAUDE.md").read_text(encoding="utf-8")
        self.assertIn("## Toss Payments", rules)
        self.assertIn("## Mail (Resend)", rules)


class NewCommand(unittest.TestCase):
    def test_needs_a_plan_or_a_stack(self):
        d = tempdir(self)
        code, out = jk(d, "new")
        self.assertEqual(code, 3)
        self.assertIn("/jigkit:plan", out)

    def test_a_guided_plan_is_refused_honestly(self):
        d = repo(self)
        product = ("# app\nWho: a\nWhat: b\n\n## Answers\n| question | answer |\n|---|---|\n"
                   + "".join(f"| {q} | {v} |\n" for q, v in [("screens", "mobile"), ("audience", "public"), ("accounts", "no"),
                                                           ("money", "none"), ("market", "n/a"), ("data", "no"), ("realtime", "no"),
                                                           ("mail", "no"), ("background", "no"), ("scale", "few")])
                   + "\n## First journey\n- open\n")
        write(d, {"product.md": product})
        code, out = jk(d, "new")
        self.assertEqual(code, 3, out)
        self.assertIn("no recipe for 'expo'", out)


if __name__ == "__main__":
    unittest.main()
