import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "git_branch_table.py"


class GitBranchTableTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.repo = Path(temp.name) / "branch example"
        self.repo.mkdir()
        self.env = {**os.environ, "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}
        self.git("init", "-qb", "main")
        self.git("config", "user.name", "Fixture")
        self.git("config", "user.email", "fixture@example.test")
        self.git("commit", "-q", "--allow-empty", "-m", "Initial commit")
        self.git("branch", "done")
        self.git("config", "remote.origin.url", "https://example.invalid/project")
        self.git("config", "remote.origin.fetch", "+refs/heads/*:refs/remotes/origin/*")
        self.git("update-ref", "refs/remotes/origin/main", "HEAD")
        self.git("branch", "--set-upstream-to=origin/main", "main")
        self.git("commit", "-q", "--allow-empty", "-m", "Mainline change")
        self.git("switch", "-qc", "topic", "done")
        self.git("commit", "-q", "--allow-empty", "-m", "Topic change")
        self.git("switch", "-q", "main")

    def git(self, *args):
        return subprocess.run(
            ["git", *args], cwd=self.repo, env=self.env, check=True, capture_output=True, encoding="utf-8",
        ).stdout.strip()

    def run_cli(self, *args):
        return subprocess.run(
            [sys.executable, str(SCRIPT), "--repo", str(self.repo), "--format", "json", *args],
            env=self.env, capture_output=True, encoding="utf-8",
        )

    def test_json_reports_current_branch_and_local_tracking_state(self):
        result = self.run_cli()

        self.assertEqual(result.returncode, 0, result.stderr)
        branches = {branch["name"]: branch for branch in json.loads(result.stdout)}
        self.assertEqual(set(branches), {"main", "done", "topic"})
        self.assertTrue(branches["main"]["current"])
        self.assertEqual(branches["main"]["sha"], self.git("rev-parse", "main"))
        self.assertEqual(branches["main"]["upstream"], "origin/main")
        self.assertEqual(branches["main"]["tracking"], "[ahead 1]")

    def test_branch_selection_uses_ancestry(self):
        for option, names in [("--merged", {"main", "done"}), ("--unmerged", {"topic"})]:
            with self.subTest(option=option):
                result = self.run_cli(option, "main")
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual({row["name"] for row in json.loads(result.stdout)}, names)

    def test_invalid_base_is_reported_without_partial_output(self):
        result = self.run_cli("--merged", "missing-branch")

        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, "")
        self.assertIn("git-branch-table", result.stderr)
