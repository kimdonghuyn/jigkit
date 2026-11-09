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

    def test_empty_folder(self):
        found = self.d({"README.md": "x"})
        self.assertEqual((found["checks"], found["deploy"]), ([], "unknown"))


if __name__ == "__main__":
    unittest.main()
