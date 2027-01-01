import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from unittest.mock import Mock

import yaml

import install

sys.path.insert(0, str(install.ROOT / ".ci"))
import policy
import revert


def workflow(path):
    # Leave 'on' as a string, as it is in GitHub's YAML dialect.
    return yaml.load(path.read_text(encoding="utf-8"), Loader=yaml.BaseLoader)


def shell(script, cwd, **env):
    return subprocess.run(["bash", "-eo", "pipefail", "-c", script], cwd=cwd,
                          env={**os.environ, **env}, capture_output=True, text=True)


def check_links(root, paths):
    for path in paths:
        for link in re.findall(r"\]\(([^)]+)\)", path.read_text(encoding="utf-8")):
            if link.startswith("https://"):
                continue
            name, _, anchor = link.partition("#")
            dest = (path.parent / name).resolve() if name else path
            if not dest.is_relative_to(root.resolve()) or not dest.is_file():
                raise AssertionError(f"Broken link from {path} to {link}")
            if anchor:
                headings = re.findall(r"^#+ (.+)$", dest.read_text(encoding="utf-8"), re.M)
                if anchor not in [text.lower().replace(" ", "-") for text in headings]:
                    raise AssertionError(f"Missing heading for {link}")


class PromotionTests(unittest.TestCase):
    def test_documentation_links(self):
        check_links(install.ROOT, [install.ROOT / "README.md", install.ROOT / "AGENTS.md",
                                  *(install.ROOT / "jakub_docs").glob("*.md"),
                                  *(install.ROOT / ".ci").glob("*.md")])

    def setUp(self):
        self.repo = "owner/project"
        self.head = {"ref": "dev", "repo": {"full_name": self.repo}, "sha": "a" * 40}
        self.pr = {"pull_request": {"base": {"ref": "main"}, "head": self.head}}
        self.run = {"event": "push", "head_sha": self.head["sha"], "head_branch": "dev",
                    "conclusion": "success", "html_url": "https://example.org/run"}
        self.get = Mock(return_value={"workflow_runs": [self.run]})

    def check(self):
        with redirect_stdout(StringIO()):
            policy.check("pull_request", self.pr, self.repo, self.get)

    def test_only_main_needs_api(self):
        policy.check("push", {}, self.repo, self.get)
        self.pr["pull_request"]["base"]["ref"] = "dev"
        self.head["ref"] = "feat/new"
        self.check()
        self.get.assert_not_called()

    def test_green_dev_sha(self):
        self.check()
        self.get.assert_called_once_with(
            f"repos/{self.repo}/actions/workflows/ci.yml/runs?branch=dev&event=push"
            f"&head_sha={self.head['sha']}&per_page=1")

    def test_feature_or_fork_cannot_promote(self):
        for ref, repo in [("feat/demo", self.repo), ("dev", "other/project"), ("DEV", self.repo)]:
            self.head.update(ref=ref, repo={"full_name": repo})
            with self.assertRaises(ValueError):
                self.check()
        self.get.assert_not_called()

    def test_wrong_or_incomplete_ci(self):
        for key, value in [("event", "pull_request"), ("head_sha", "b" * 40),
                           ("head_branch", "main"), ("conclusion", None),
                           ("conclusion", "failure"), ("conclusion", "cancelled")]:
            self.get.return_value = {"workflow_runs": [{**self.run, key: value}]}
            with self.assertRaises(ValueError):
                self.check()
        self.get.return_value = {"workflow_runs": []}
        with self.assertRaises(ValueError):
            self.check()

    def test_required_rules_match_the_gate(self):
        for branch in ("dev", "main"):
            spec = json.loads((install.ROOT / f".ci/rulesets/{branch}.json").read_bytes())
            self.assertEqual(spec["conditions"]["ref_name"]["include"], [f"refs/heads/{branch}"])
            self.assertEqual(spec["bypass_actors"], [])
            self.assertEqual(spec["enforcement"], "active")
            rules = {rule["type"]: rule.get("parameters") for rule in spec["rules"]}
            self.assertIn("non_fast_forward", rules)
            self.assertIn("deletion", rules)
            self.assertEqual(rules["pull_request"]["allowed_merge_methods"], ["merge"])
            checks = rules["required_status_checks"]
            self.assertTrue(checks["strict_required_status_checks_policy"])
            self.assertEqual(checks["required_status_checks"],
                             [{"context": f"CI gate ({branch})", "integration_id": 15368}])

    def test_gate_executes_and_fails_closed(self):
        ci = workflow(install.ROOT / install.WORKFLOWS / "ci.yml")
        gate = ci["jobs"]["gate"]
        self.assertIn("CI gate ({0})", gate["name"])
        self.assertIn("github.base_ref", gate["name"])
        self.assertEqual(gate["if"], "always()")
        self.assertEqual(gate["needs"], ["policy", "checks"])
        for policy_result in ("success", "failure", "skipped", "cancelled"):
            for checks in ("success", "failure", "skipped", "cancelled"):
                result = shell(gate["steps"][0]["run"], install.ROOT,
                               POLICY=policy_result, CHECKS=checks)
                self.assertEqual(result.returncode == 0, policy_result == checks == "success")


class Repository(unittest.TestCase):
    def git(self, *args):
        return revert.git(self.root, *args)

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "app"
        self.root.mkdir()
        self.git("init", "--quiet", "-b", "main")
        self.git("config", "user.email", "test@example.org")
        self.git("config", "user.name", "CI test")
        self.git("config", "commit.gpgsign", "false")
        self.git("config", "core.autocrlf", "false")
        self.commit("app", "good")
        self.stable = self.git("rev-parse", "HEAD")
        self.git("branch", "dev")
        self.git("switch", "-q", "-c", "feat/ci", "dev")

    def commit(self, name, value):
        (self.root / name).write_text(value, encoding="utf-8")
        self.git("add", name)
        self.git("commit", "-q", "-m", value)

    def test_install_all_profiles_and_lint(self):
        for profile in install.PROFILES:
            with self.subTest(profile=profile), redirect_stdout(StringIO()):
                project = self.root.parent / profile
                self.git("clone", "-q", "--local", str(self.root), str(project))
                install.install(project, profile)
                install.install(project, profile)
                self.assertEqual((project / ".ci/MIGRATION.md").read_bytes(),
                                 (install.ROOT / ".ci/MIGRATION.md").read_bytes())
                check_links(project, (project / ".ci").glob("*.md"))
                workflows = project / install.WORKFLOWS
                ci = workflow(workflows / "ci.yml")
                self.assertEqual(ci["on"]["pull_request"]["branches"], ["dev", "main"])
                self.assertEqual(ci["on"]["push"]["branches"], ["**"])
                self.assertEqual(ci["permissions"], {"contents": "read"})
                self.assertEqual("publish" in ci["jobs"], profile == "web")
                self.assertEqual((workflows / "pages.yml").exists(), profile == "web")
                tests = workflow(workflows / "checks.yml")
                self.assertEqual(tests["on"], "workflow_call")
                self.assertEqual(tests["permissions"], {"contents": "read"})
                self.assertNotIn("if", tests["jobs"]["test"])
                if profile == "custom":
                    script = tests["jobs"]["test"]["steps"][-1]["run"]
                    self.assertNotEqual(shell(script, project).returncode, 0)
                for path in workflows.glob("*.yml"):
                    for line in path.read_text().splitlines():
                        if "uses: actions/" in line:
                            self.assertRegex(line, r"@[a-f0-9]{40} # v")
                subprocess.run(["actionlint"], cwd=project, check=True)

    def test_migration_preview_preserves_existing_workflow(self):
        existing = self.root / install.WORKFLOWS / "ci.yml"
        existing.parent.mkdir(parents=True)
        existing.write_bytes(b"existing CI")
        preview = self.root.parent / "ci-preview"
        self.git("init", "-q", "-b", "chore/preview", str(preview))
        with redirect_stdout(StringIO()):
            install.install(preview, "custom")
        self.assertTrue((preview / ".ci/MIGRATION.md").is_file())
        self.assertTrue((preview / install.WORKFLOWS / "ci.yml").is_file())
        self.assertEqual(existing.read_bytes(), b"existing CI")
        self.assertFalse((self.root / ".ci").exists())

    def test_no_partial_install_on_conflict(self):
        existing = self.root / install.WORKFLOWS / "checks.yml"
        existing.parent.mkdir(parents=True)
        existing.write_bytes(b"existing")
        with self.assertRaises(ValueError):
            install.install(self.root, "web")
        self.assertEqual(existing.read_bytes(), b"existing")
        self.assertFalse((self.root / ".ci").exists())
        self.assertFalse((existing.parent / "ci.yml").exists())

    def test_protected_checkout_refused(self):
        for branch in ("main", "dev"):
            self.git("switch", "-q", branch)
            with self.assertRaises(ValueError):
                install.install(self.root, "ios")

    def test_revert_keeps_new_dev_changes_and_original_checkout(self):
        self.git("switch", "-q", "dev")
        self.commit("app", "bug")
        self.git("switch", "-q", "main")
        self.git("merge", "-q", "--no-ff", "dev", "-m", "release")
        self.git("update-ref", "refs/remotes/origin/main", "main")
        self.git("switch", "-q", "dev")
        self.commit("other", "unreleased")
        self.git("update-ref", "refs/remotes/origin/dev", "dev")
        self.git("switch", "-q", "feat/ci")
        (self.root / "app").write_bytes(b"unsaved")
        target = self.root.parent / "recovery"
        with self.assertRaises(ValueError):
            revert.prepare(self.root, "b" * 40, target)
        revert.prepare(self.root, self.stable)
        self.assertFalse(target.exists())
        revert.prepare(self.root, self.stable, target)
        self.assertEqual(revert.git(target, "diff", "--cached", "--name-only"), "app")
        self.assertEqual(revert.git(target, "show", ":app"), "good")
        self.assertEqual((target / "other").read_bytes(), b"unreleased")
        self.assertEqual((self.root / "app").read_bytes(), b"unsaved")
        self.assertEqual(self.git("branch", "--show-current"), "feat/ci")
