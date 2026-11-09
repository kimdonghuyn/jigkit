import json
import unittest

from _util import tempdir, write

from jigkit import detect


def names(found):
    return {(c["name"], c["run"], c.get("cwd", ".")) for c in found["checks"]}


class Detect(unittest.TestCase):
    def d(self, files):
        root = tempdir(self)
        write(root, files)
        return detect.detect(root)

    def test_node_package_manager_and_scripts(self):
        found = self.d({"package.json": json.dumps({"scripts": {"test": "vitest", "lint": "eslint .", "build": "vite build",
                                                                 "typecheck": "tsc --noEmit"}}),
                        "pnpm-lock.yaml": ""})
        self.assertEqual(names(found), {("test", "pnpm test", "."), ("lint", "pnpm lint", "."),
                                        ("build", "pnpm build", "."), ("typecheck", "pnpm typecheck", ".")})
        self.assertEqual(found["stacks"], ["node"])

    def test_npm_placeholder_test_script_is_ignored(self):
        found = self.d({"package.json": json.dumps({"scripts": {"test": 'echo "Error: no test specified" && exit 1'}})})
        self.assertEqual(found["checks"], [])

    def test_python_pytest_and_unittest(self):
        self.assertIn(("test", "{python} -m pytest", "."), names(self.d({"pyproject.toml": "[tool.pytest.ini_options]\n"})))
        self.assertIn(("test", "{python} -m unittest discover -s tests", "."),
                      names(self.d({"tests/test_a.py": "import unittest\n"})))

    def test_python_tools_run_through_the_project_interpreter(self):
        # ruff and mypy installed in .venv are not on PATH; run them as modules of the project's python
        found = names(self.d({"pyproject.toml": "[project]\ndependencies = []\n[dependency-groups]\ndev = ['ruff', 'mypy', 'pytest']\n"}))
        self.assertIn(("lint", "{python} -m ruff check .", "."), found)
        self.assertIn(("typecheck", "{python} -m mypy .", "."), found)

    def test_go_rust_gradle_maven(self):
        self.assertIn(("test", "go test ./...", "."), names(self.d({"go.mod": "module x\n"})))
        self.assertIn(("test", "cargo test", "."), names(self.d({"Cargo.toml": "[package]\n"})))
        self.assertIn(("test", "{gradlew} test", "."), names(self.d({"gradlew": "", "build.gradle": ""})))
        self.assertIn(("test", "{mvnw} -q test", "."), names(self.d({"pom.xml": "<project/>", "mvnw": ""})))

    def test_makefile_targets(self):
        found = names(self.d({"Makefile": "test:\n\tpytest\nlint:\n\truff .\nVAR := 1\n"}))
        self.assertTrue({("test", "make test", "."), ("lint", "make lint", ".")} <= found)

    def test_frontend_backend_in_one_repo(self):
        found = self.d({"frontend/package.json": json.dumps({"scripts": {"test": "jest"}}),
                        "backend/go.mod": "module x\n"})
        self.assertIn(("test:frontend", "npm test", "frontend"), names(found))
        self.assertIn(("test:backend", "go test ./...", "backend"), names(found))

    def test_tests_folder_is_not_a_sub_project(self):
        found = self.d({"tests/test_a.py": "", "tests/helpers.py": ""})
        self.assertEqual([c["name"] for c in found["checks"]], ["test"])

    def test_maven_modules_are_covered_by_the_root(self):
        found = self.d({"pom.xml": "<modules/>", "mvnw": "", "core/pom.xml": "<project/>", "api/pom.xml": "<project/>"})
        self.assertEqual([c["name"] for c in found["checks"]], ["test"])

    def test_node_workspace_packages_are_covered_by_the_root(self):
        found = self.d({"package.json": json.dumps({"workspaces": ["apps/*"], "scripts": {"test": "turbo test"}}),
                        "web/package.json": json.dumps({"scripts": {"test": "jest"}})})
        self.assertEqual([c["name"] for c in found["checks"]], ["test"])

    def test_deploy_detection_and_reasons(self):
        found = self.d({"vercel.json": "{}", "package.json": json.dumps({"scripts": {"build": "next build"}})})
        self.assertEqual(found["deploy"], "vercel")
        self.assertTrue(all(c["why"] for c in found["checks"]))

    def test_create_next_app_defaults_have_no_test_and_say_so(self):
        found = self.d({"package.json": json.dumps({"scripts": {"dev": "next dev", "build": "next build", "start": "next start",
                                                                 "lint": "eslint"}, "dependencies": {"next": "16.0.0"}})})
        self.assertIn("nextjs", found["stacks"])
        self.assertEqual({c["name"] for c in found["checks"]}, {"lint", "build"})
        self.assertTrue(any("no test check" in w for w in found["warnings"]))

    def test_a_test_script_that_runs_no_test_runner_is_not_a_test(self):
        """Found in a popular commerce template: scripts.test runs a formatter."""
        found = self.d({"package.json": json.dumps({"scripts": {"test": "pnpm prettier:check", "prettier:check": "prettier --check ."}}),
                        "pnpm-lock.yaml": ""})
        self.assertEqual([c["name"] for c in found["checks"]], ["test-script"])
        self.assertIn("no test runner", found["checks"][0]["why"])
        self.assertTrue(any("no test check" in w for w in found["warnings"]))
        for script in ("turbo run test", "vitest run", "pnpm test:unit", "node --test", "mocha --require test/support/env",
                       "./scripts/run-tests.sh"):
            found = self.d({"package.json": json.dumps({"scripts": {"test": script, "test:unit": "jest"}})})
            self.assertEqual(found["checks"][0]["name"], "test", script)

    def test_test_unit_script_and_e2e_as_optional(self):
        found = self.d({"package.json": json.dumps({"scripts": {"test:unit": "vitest run", "test:e2e": "playwright test",
                                                                 "build": "next build"}})})
        self.assertIn(("test", "npm run test:unit", "."), names(found))
        self.assertEqual([(c["name"], c["run"]) for c in found["optional"]], [("e2e", "npm run test:e2e")])
        self.assertNotIn("e2e", {c["name"] for c in found["checks"]})
        self.assertFalse(any("no test check" in w for w in found["warnings"]))

    def test_playwright_config_without_script(self):
        found = self.d({"package.json": json.dumps({"scripts": {"test": "vitest"}, "devDependencies": {"@playwright/test": "1"}}),
                        "pnpm-lock.yaml": "", "playwright.config.ts": ""})
        self.assertEqual([c["run"] for c in found["optional"]], ["pnpm exec playwright test"])

    def test_env_template_without_env_file_warns(self):
        found = self.d({"package.json": json.dumps({"scripts": {"build": "next build"}}), ".env.example": "DATABASE_URL="})
        self.assertTrue(any(".env.example" in w for w in found["warnings"]))
        found = self.d({"package.json": json.dumps({"scripts": {"build": "next build"}}), ".env.example": "X=", ".env.local": "X=1"})
        self.assertFalse(any(".env.example" in w for w in found["warnings"]))

    def test_empty_folder(self):
        found = self.d({"README.md": "x"})
        self.assertEqual((found["checks"], found["deploy"]), ([], "unknown"))


if __name__ == "__main__":
    unittest.main()
