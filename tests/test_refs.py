"""References (references/<journey>.md): real screens a person picked for each journey step."""
import json
import unittest

from _util import jk, repo, write

JOURNEY = """# First purchase

## Steps

| step | screen | the user | done when |
|---|---|---|---|
| browse | / | scans the products | opens one |
| checkout | /checkout | reviews and pays | sees the order |
| email | - | gets a receipt | |
"""

REFS = """# References — purchase

| step | from | link | take | avoid |
|---|---|---|---|---|
| browse | Shop A | https://mobbin.com/screens/aaa | price right under the name | autoplay banner |
| checkout | Shop B | https://pageflows.com/flows/bbb | one column, total stays visible | upsell modal |
"""


def project(test, refs=REFS, journey=JOURNEY):
    files = {"journeys/purchase.md": journey}
    if refs is not None:
        files["references/purchase.md"] = refs
    return repo(test, files)


class Refs(unittest.TestCase):
    def test_complete_references_pass(self):
        d = project(self)
        code, out = jk(d, "refs")
        self.assertEqual(code, 0, out)
        self.assertIn("Shop A", out)

    def test_steps_without_a_reference_show_where_to_look(self):
        d = project(self, refs=None)
        code, out = jk(d, "refs")
        self.assertEqual(code, 1, out)
        self.assertIn("browse", out)
        self.assertIn("checkout", out)       # search phrase for the checkout step
        self.assertIn("mobbin.com", out)
        self.assertNotIn("email", out)        # no screen, nothing to look up

    def test_step_without_a_screen_needs_no_reference(self):
        d = project(self)
        code, out = jk(d, "--json", "refs")
        data = json.loads(out)
        self.assertEqual([s["step"] for s in data["missing"]], [])

    def test_take_and_from_are_required(self):
        d = project(self, refs=REFS.replace("price right under the name", "").replace("| Shop B |", "| |"))
        code, out = jk(d, "refs")
        self.assertEqual(code, 1, out)
        self.assertIn("take", out)
        self.assertIn("from", out)

    def test_link_must_be_a_web_address(self):
        d = project(self, refs=REFS.replace("https://mobbin.com/screens/aaa", "javascript:alert(1)"))
        code, out = jk(d, "refs")
        self.assertEqual(code, 1, out)
        self.assertIn("link", out)

    def test_one_product_alone_is_copying(self):
        d = project(self, refs=REFS.replace("| Shop B |", "| Shop A |"))
        code, out = jk(d, "refs")
        self.assertEqual(code, 1, out)
        self.assertIn("Shop A", out)
        self.assertIn("at least 2", out)

    def test_designing_a_step_from_scratch_needs_a_reason(self):
        no_ref = REFS.replace("| checkout | Shop B | https://pageflows.com/flows/bbb | one column, total stays visible | upsell modal |",
                              "| checkout | - | - | | |")
        d = project(self, refs=no_ref)
        code, out = jk(d, "refs")
        self.assertEqual(code, 1, out)
        ok = no_ref.replace("| checkout | - | - | | |", "| checkout | - | - | none: our payment form is set by the provider | |")
        write(d, {"references/purchase.md": ok})
        code, out = jk(d, "refs")
        self.assertEqual(code, 0, out)

    def test_references_for_an_unknown_journey_or_step(self):
        d = project(self, refs=REFS + "| ship | Shop C | https://refero.design/x | tracking map | |\n")
        write(d, {"references/signup.md": REFS})
        code, out = jk(d, "refs")
        self.assertEqual(code, 1, out)
        self.assertIn("ship", out)
        self.assertIn("signup", out)

    def test_board_is_written_and_escapes_what_people_typed(self):
        d = project(self, refs=REFS.replace("autoplay banner", "<script>alert(1)</script>"))
        code, out = jk(d, "refs", "board")
        self.assertEqual(code, 0, out)
        html = (d / "references" / "board.html").read_text(encoding="utf-8")
        self.assertIn("Shop A", html)
        self.assertIn("https://pageflows.com/flows/bbb", html)
        self.assertNotIn("<script>alert(1)</script>", html)
        self.assertIn("&lt;script&gt;", html)

    def test_board_without_references_lists_where_to_look(self):
        d = project(self, refs=None)
        code, out = jk(d, "refs", "board")
        self.assertEqual(code, 0, out)
        html = (d / "references" / "board.html").read_text(encoding="utf-8")
        self.assertIn("https://mobbin.com", html)
        self.assertIn("checkout", html)

    CANDIDATES = [
        {"n": 1, "name": "Shop A", "source": "Land-book", "page": "https://land-book.com/websites/1-shop-a",
         "image": "https://cdn.land-book.com/a.webp", "note": "big product photos"},
        {"n": 2, "name": "Shop C", "source": "Lapa Ninja", "page": "https://www.lapa.ninja/post/shop-c",
         "image": "https://cdn.lapa.ninja/c.webp", "note": "calm grid"},
    ]

    def with_candidates(self, candidates=None, refs=None, name="purchase"):
        d = project(self, refs=refs)
        write(d, {f"references/candidates/{name}.json": json.dumps(candidates or self.CANDIDATES)})
        return d

    def test_candidates_are_shown_numbered_and_picked_ones_marked(self):
        picked = REFS.replace("https://mobbin.com/screens/aaa", "https://land-book.com/websites/1-shop-a")
        d = self.with_candidates(refs=picked)
        code, out = jk(d, "refs", "board")
        html = (d / "references" / "board.html").read_text(encoding="utf-8")
        self.assertIn("https://cdn.land-book.com/a.webp", html)
        self.assertIn("https://www.lapa.ninja/post/shop-c", html)
        self.assertRegex(html, r'class="cand picked"[^>]*>.*?Shop A', )
        self.assertNotRegex(html, r'class="cand picked"[^>]*>.*?Shop C')

    def test_refs_says_candidates_are_waiting(self):
        d = self.with_candidates(refs=None)
        code, out = jk(d, "refs")
        self.assertEqual(code, 1, out)
        self.assertIn("2 candidate(s)", out)

    def test_bad_candidates_are_reported(self):
        bad = [dict(self.CANDIDATES[0], page="javascript:alert(1)"), dict(self.CANDIDATES[1], n=1)]
        d = self.with_candidates(bad)
        code, out = jk(d, "refs")
        self.assertIn("page", out)
        self.assertIn("number 1", out)
        d = self.with_candidates(name="signup")
        code, out = jk(d, "refs")
        self.assertIn("signup", out)

    def test_no_journeys(self):
        d = repo(self)
        code, out = jk(d, "refs")
        self.assertEqual(code, 1, out)
        self.assertIn("journey", out)


if __name__ == "__main__":
    unittest.main()
