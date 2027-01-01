import json
import tempfile
import unittest
from pathlib import Path

from test_pipeline import install, shell, workflow


class PagesTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.jobs = workflow(install.ROOT / "profiles/web/pages.yml")["jobs"]
        self.run = {"repository": {"full_name": "owner/project"}, "head_branch": "main",
                    "conclusion": "success", "event": "push", "path": ".github/workflows/ci.yml",
                    "run_attempt": 2, "head_sha": "a" * 40, "html_url": "https://example.org/run"}

    def restore(self, run_id="123", **changes):
        (self.root / "fixture.json").write_text(json.dumps({**self.run, **changes}))
        verify = self.jobs["restore"]["steps"][0]["run"]
        return shell('gh() { cat fixture.json; }\n' + verify, self.root,
                     GITHUB_OUTPUT="out", GITHUB_STEP_SUMMARY="summary",
                     GITHUB_REPOSITORY="owner/project", RUN_ID=run_id)

    def test_select_known_good_build(self):
        result = self.restore()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual((self.root / "out").read_text().strip(), "attempt=2")
        self.assertIn(self.run["head_sha"], (self.root / "summary").read_text())

    def test_reject_unsafe_restore_source(self):
        for changes in ({"head_branch": "dev"}, {"event": "pull_request"},
                        {"conclusion": "failure"}, {"path": ".github/workflows/other.yml"},
                        {"repository": {"full_name": "another/project"}}, {"run_id": "1/../2"}):
            self.assertNotEqual(self.restore(**changes).returncode, 0)
        self.assertFalse((self.root / "out").exists())

    def test_reject_stale_deployment(self):
        script = self.jobs["deploy"]["steps"][0]["run"]
        for branch, sha, ok in [("main", "new", True), ("main", "old", False), ("dev", "new", False)]:
            result = shell('gh() { echo new; }\n' + script, self.root,
                           GITHUB_REF=f"refs/heads/{branch}", GITHUB_SHA=sha, GITHUB_REPOSITORY="a/b")
            self.assertEqual(result.returncode == 0, ok)

    def test_publish_requires_main_push_and_gate(self):
        ci = install.render("web")[".github/workflows/ci.yml"].decode()
        publish = ci.split("\n  publish:\n")[1]
        for condition in ("needs: gate", "github.event_name == 'push'",
                          "github.ref == 'refs/heads/main'", "needs.gate.result == 'success'"):
            self.assertIn(condition, publish)
        deploy = self.jobs["deploy"]
        self.assertEqual(deploy["environment"]["name"], "github-pages")
        self.assertIn("needs.restore.result == 'success'", deploy["if"])
        self.assertNotIn("pages", self.jobs["restore"]["permissions"])
        self.assertNotIn("actions/checkout", str(deploy))

    def test_run_web_checks_offline(self):
        manifest = {
            "name": "sample", "version": "1.0.0", "private": True,
            "scripts": {"lint": "node --check build.js", "test": "node test.js",
                        "build": "node build.js"},
        }
        (self.root / "package.json").write_text(json.dumps(manifest))
        (self.root / "package-lock.json").write_text(json.dumps({
            "name": "sample", "version": "1.0.0", "lockfileVersion": 3,
            "packages": {"": {"name": "sample", "version": "1.0.0"}},
        }))
        (self.root / "build.js").write_text(
            "const fs = require('node:fs'); fs.mkdirSync('dist');"
            "fs.writeFileSync('dist/index.html', '<p>Hello</p>');")
        test = self.root / "test.js"
        test.write_text("require('node:assert').equal(2 + 2, 4);")
        steps = workflow(install.ROOT / "profiles/web/checks.yml")["jobs"]["test"]["steps"]
        commands = "\n".join(step["run"] for step in steps if "run" in step)
        result = shell(commands, self.root, npm_config_offline="true")
        self.assertEqual(result.returncode, 0, result.stderr)
        output = self.root / "dist/index.html"
        self.assertTrue(output.exists())
        output.write_bytes(b"")
        self.assertNotEqual(shell(steps[-2]["run"], self.root).returncode, 0)
        test.write_text("process.exit(42)")
        self.assertNotEqual(shell("npm test", self.root, npm_config_offline="true").returncode, 0)
