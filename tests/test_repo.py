"""Repository-level guarantees: manifests agree, the icon meets the plugin spec,
both READMEs list the same commands, and no organisation-specific data leaks in."""
import json
import re
import struct
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TEXT_SUFFIXES = {".md", ".json", ".jsonl", ".py", ".yml", ".yaml", ".toml", ".txt", ".svg", ".html", ".sh", ""}


def load(rel):
    return json.loads((ROOT / rel).read_text(encoding="utf-8"))


class Manifests(unittest.TestCase):
    def test_names_and_versions_agree(self):
        plugin = load(".claude-plugin/plugin.json")
        market = load(".claude-plugin/marketplace.json")
        listed = [p for p in market["plugins"] if p["name"] == plugin["name"]]
        self.assertEqual(plugin["name"], "jigkit")
        self.assertEqual(len(listed), 1, "marketplace.json must list the plugin once")
        self.assertEqual(listed[0]["version"], plugin["version"],
                         "bump version in plugin.json and marketplace.json together")
        self.assertRegex(plugin["version"], r"^\d+\.\d+\.\d+$")

    def test_changelog_mentions_current_version(self):
        version = load(".claude-plugin/plugin.json")["version"]
        self.assertIn(f"## {version}", (ROOT / "CHANGELOG.md").read_text(encoding="utf-8"))


class Icon(unittest.TestCase):
    def test_icon_is_square_png_within_spec(self):
        data = (ROOT / ".claude-plugin/icon.png").read_bytes()
        self.assertEqual(data[:8], b"\x89PNG\r\n\x1a\n")
        width, height = struct.unpack(">II", data[16:24])
        self.assertEqual(width, height)
        self.assertTrue(512 <= width <= 2048, width)
        self.assertLess(len(data), 2 * 1024 * 1024)


class Readmes(unittest.TestCase):
    def test_both_languages_list_the_same_commands(self):
        en = (ROOT / "README.md").read_text(encoding="utf-8")
        ko = (ROOT / "README.ko.md").read_text(encoding="utf-8")
        commands = lambda text: set(re.findall(r"`(/jigkit:[a-z-]+)", text))
        self.assertTrue(commands(en))
        self.assertEqual(commands(en), commands(ko), "update README.md and README.ko.md together")
        self.assertIn("README.ko.md", en)
        self.assertIn("README.md", ko)

    def test_install_commands_exist_and_match(self):
        """`/plugin install jigkit --marketplace …` once shipped in the README; that option does not exist."""
        en = (ROOT / "README.md").read_text(encoding="utf-8")
        ko = (ROOT / "README.ko.md").read_text(encoding="utf-8")
        install = lambda text: re.findall(r"^/plugin .*$", text, re.M)
        self.assertEqual(install(en), ["/plugin marketplace add kimdonghuyn/jigkit", "/plugin install jigkit@jigkit"])
        self.assertEqual(install(en), install(ko))
        market = load(".claude-plugin/marketplace.json")
        self.assertEqual(market["name"], "jigkit", "the install command names the marketplace: jigkit@<marketplace>")


class Skills(unittest.TestCase):
    def test_commands_do_not_ride_in_a_shell_variable(self):
        """`JK="python3 …/jk.py"` then `$JK plan` works in bash and fails in zsh, the default shell on macOS:
        zsh does not split the variable into words and looks for one file named `python3 …/jk.py`."""
        hits = [f"{p.relative_to(ROOT)}:{n}" for p in sorted((ROOT / "skills").glob("*/SKILL.md"))
                for n, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1) if re.search(r"\$JK\b|\bJK=", line)]
        self.assertEqual(hits, [])

    def test_nothing_says_a_step_that_exists_is_missing(self):
        """Skills once told the assistant that the interview and project creation were "not built yet" and to
        create the project by hand instead — after both existed."""
        stale = re.compile(r"not built yet|when available; until then", re.I)
        files = sorted((ROOT / "skills").glob("*/SKILL.md")) + [ROOT / "lib" / "jigkit" / "status.py"]
        hits = [str(p.relative_to(ROOT)) for p in files if stale.search(p.read_text(encoding="utf-8"))]
        self.assertEqual(hits, [])


class NoOrganisationData(unittest.TestCase):
    """The repository will be public. Company names, internal hosts and chat IDs must never be committed."""

    PATTERNS = [
        re.compile(r"intube", re.I),
        re.compile(r"\b[CU]0[A-Z0-9]{8,}\b"),          # Slack channel / user IDs
        re.compile(r"\b\d{1,3}(?:\.\d{1,3}){3}:\d{2,5}\b"),  # raw IP:port hosts
    ]

    def test_no_organisation_specific_strings(self):
        hits = []
        for path in ROOT.rglob("*"):
            if ".git" in path.parts or not path.is_file() or path.suffix not in TEXT_SUFFIXES:
                continue
            if path.resolve() == Path(__file__).resolve():
                continue
            text = path.read_text(encoding="utf-8", errors="ignore")
            for pattern in self.PATTERNS:
                for match in pattern.finditer(text):
                    line = text.count("\n", 0, match.start()) + 1
                    hits.append(f"{path.relative_to(ROOT)}:{line}: {match.group(0)}")
        self.assertEqual(hits, [], "organisation-specific data found:\n" + "\n".join(hits))


if __name__ == "__main__":
    unittest.main()
