"""User journeys (journeys/*.md): the flow a person walks, checked as code by `done`."""
import json
import unittest

from _util import config, jk, repo, write, PY_OK

JOURNEY = """# First purchase

Who: a visitor who arrived from a shared link
Goal: buy one item without creating an account

## Steps

| step | screen | the user | done when |
|---|---|---|---|
| browse | / | looks at products | opens a product |
| product | /products/[id] | reads the detail | adds it to the cart |
| pay | /checkout | pays | sees the order number |

## Data

| step | data | when | why |
|---|---|---|---|
| browse | product list | cached | changes a few times a day |
| product | stock count | now | |
| pay | payment result | now | |
| pay | confirmation email | later | sending mail must not slow the payment page |
"""

APP = {
    "src/app/layout.tsx": "export default function L({children}){return children}\n",
    "src/app/page.tsx": "track('purchase.browse')\n",
    "src/app/(shop)/products/[id]/page.tsx": "track('purchase.product')\n",
    "src/app/checkout/page.tsx": "track('purchase.pay')\n",
    "e2e/purchase.spec.ts": "test('purchase', () => { expect(events).toEqual(['purchase.browse', 'purchase.product', 'purchase.pay']) })\n",
    "journeys/purchase.md": JOURNEY,
}
E2E = {"name": "e2e", "run": PY_OK}


def project(test, **changes):
    files = dict(APP)
    for k, v in changes.items():
        k = k.replace("__", "/")
        if v is None:
            files.pop(k)
        else:
            files[k] = v
    d = repo(test, files)
    config(d, [{"name": "test", "run": PY_OK}, E2E])
    return d


class Journey(unittest.TestCase):
    def test_complete_journey_passes_and_shows_the_stack_pattern(self):
        d = project(self)
        code, out = jk(d, "journey")
        self.assertEqual(code, 0, out)
        self.assertIn("purchase", out)
        self.assertIn("confirmation email", out)
        self.assertIn("later", out)
        code, out = jk(d, "done", "--no-history")
        self.assertEqual(code, 0, out)
        self.assertRegex(out, r"✓ journey\s+pass")

    def test_missing_screen_is_reported(self):
        d = project(self, **{"src/app/checkout/page.tsx": None})
        code, out = jk(d, "journey")
        self.assertEqual(code, 1, out)
        self.assertIn("/checkout", out)

    def test_route_groups_and_explicit_files_resolve(self):
        text = JOURNEY.replace("| pay | /checkout |", "| pay | src/app/checkout/page.tsx |")
        d = project(self, **{"journeys/purchase.md": text})
        code, out = jk(d, "journey")
        self.assertEqual(code, 0, out)

    def test_funnel_event_missing_from_the_app_is_reported(self):
        d = project(self, **{"src/app/checkout/page.tsx": "export default 1\n"})
        code, out = jk(d, "journey")
        self.assertEqual(code, 1, out)
        self.assertIn("purchase.pay", out)

    def test_journey_test_must_walk_every_step(self):
        d = project(self, **{"e2e/purchase.spec.ts": "test('x', () => { expect(events).toEqual(['purchase.browse']) })\n"})
        code, out = jk(d, "journey")
        self.assertEqual(code, 1, out)
        self.assertIn("purchase.product", out)

    def test_unknown_timing_and_missing_reason_are_reported(self):
        text = JOURNEY.replace("| stock count | now | |", "| stock count | soonish | |") \
                      .replace("| changes a few times a day |", "| |")
        d = project(self, **{"journeys/purchase.md": text})
        code, out = jk(d, "journey")
        self.assertEqual(code, 1, out)
        self.assertIn("soonish", out)
        self.assertIn("product list", out)

    def test_data_for_an_unknown_step_is_reported(self):
        d = project(self, **{"journeys/purchase.md": JOURNEY + "| ship | tracking number | live | courier pushes updates |\n"})
        code, out = jk(d, "journey")
        self.assertEqual(code, 1, out)
        self.assertIn("ship", out)

    def test_screens_need_a_configured_browser_test(self):
        d = project(self)
        config(d, [{"name": "test", "run": PY_OK}])
        code, out = jk(d, "journey")
        self.assertEqual(code, 1, out)
        self.assertIn("e2e", out)

    def test_done_is_rejected_when_the_journey_is_broken(self):
        d = project(self, **{"src/app/checkout/page.tsx": None})
        code, out = jk(d, "done", "--no-history")
        self.assertEqual(code, 1, out)
        self.assertRegex(out, r"✗ journey\s+fail")

    def test_no_journeys_changes_nothing(self):
        d = project(self, **{"journeys/purchase.md": None})
        code, out = jk(d, "done", "--no-history")
        self.assertEqual(code, 0, out)
        self.assertNotIn("journey", out)
        code, out = jk(d, "journey")
        self.assertEqual(code, 0, out)

    def test_journey_without_screens_needs_no_browser(self):
        text = JOURNEY.replace("| / |", "| - |").replace("| /products/[id] |", "| - |").replace("| /checkout |", "| - |")
        d = project(self, **{"journeys/purchase.md": text})
        config(d, [{"name": "test", "run": PY_OK}])
        code, out = jk(d, "journey")
        self.assertEqual(code, 0, out)

    def test_nextjs_pattern_follows_cache_components(self):
        d = project(self, **{"package.json": '{"dependencies": {"next": "16.4.5"}}',
                             "next.config.ts": "export default { cacheComponents: true }\n"})
        code, out = jk(d, "--json", "journey")
        rows = json.loads(out)["journeys"][0]["data"]
        self.assertIn("use cache", next(r["pattern"] for r in rows if r["when"] == "cached"))
        write(d, {"next.config.ts": "export default {}\n"})
        code, out = jk(d, "--json", "journey")
        rows = json.loads(out)["journeys"][0]["data"]
        self.assertIn("revalidate", next(r["pattern"] for r in rows if r["when"] == "cached"))

    def test_removing_a_step_blocks_like_a_weakened_test(self):
        d = project(self)
        write(d, {"journeys/purchase.md": JOURNEY.replace("| product | /products/[id] | reads the detail | adds it to the cart |\n", "")
                                                 .replace("| product | stock count | now | |\n", "")})
        code, out = jk(d, "weaken")
        self.assertIn("removed-journey-step", out)
        self.assertIn("product", out)
        code, out = jk(d, "done", "--no-history")
        self.assertEqual(code, 1, out)
        code, out = jk(d, "done", "--no-history", "--accept-test-changes", "product page merged into browse")
        self.assertEqual(code, 0, out)

    def test_deleting_a_journey_blocks(self):
        d = project(self)
        (d / "journeys" / "purchase.md").unlink()
        code, out = jk(d, "weaken")
        self.assertEqual(out.count("removed-journey-step"), 3, out)

    def test_adding_steps_or_editing_text_does_not_block(self):
        d = project(self)
        write(d, {"journeys/purchase.md": JOURNEY.replace("looks at products", "scans the products")})
        code, out = jk(d, "weaken")
        self.assertNotIn("removed-journey-step", out)

    def test_json_output(self):
        d = project(self)
        code, out = jk(d, "--json", "journey")
        data = json.loads(out)
        self.assertEqual(data["journeys"][0]["id"], "purchase")
        self.assertEqual([s["id"] for s in data["journeys"][0]["steps"]], ["browse", "product", "pay"])
        self.assertEqual(data["problems"], [])


if __name__ == "__main__":
    unittest.main()
