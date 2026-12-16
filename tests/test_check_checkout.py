"""scripts/check_checkout.py: a main checkout that is behind origin/main is reported."""

import subprocess
import unittest
from unittest.mock import patch

import check_checkout
from lib import wkrepo
from tests import support

IDENTITY = ("-c", "user.name=Test", "-c", "user.email=test@example.com")
SETTINGS = ("-c", "commit.gpgsign=false", "-c", "init.defaultBranch=main")


class CheckCheckoutTests(unittest.TestCase):
    def setUp(self):
        self.main = support.temp_dir(self, "checkout-") / "repo"
        self.main.mkdir()
        self.git("init", "--quiet", "--initial-branch=main")
        self.commit(".claude/skills/one/SKILL.md", "old")
        self.old = self.git("rev-parse", "HEAD")
        self.use(self.main)

    def git(self, *args, folder=None):
        command = [wkrepo.executable("git"), *IDENTITY, *SETTINGS, "-C", str(folder or self.main)]
        done = subprocess.run([*command, *args], capture_output=True, text=True, check=True)
        return done.stdout.strip()

    def commit(self, path, text):
        target = self.main / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")
        self.git("add", "--all")
        self.git("commit", "--quiet", "-m", f"change {path}")

    def use(self, folder):
        """Make the script believe it lives in this checkout."""
        support.start(self, patch.object(check_checkout, "ROOT", folder))

    def fall_behind(self, path=".claude/skills/one/SKILL.md"):
        """Give origin/main one commit that the main checkout does not have."""
        self.commit(path, "new")
        self.git("update-ref", "refs/remotes/origin/main", "HEAD")
        self.git("reset", "--quiet", "--hard", self.old)

    def run_check(self, *argv):
        return support.run_main(check_checkout.main, *argv)

    def test_a_main_checkout_on_current_main_passes(self):
        self.git("update-ref", "refs/remotes/origin/main", "HEAD")
        result = self.run_check()
        self.assertEqual(result.code, 0, result.out)
        self.assertIn("up to date with origin/main", result.out)

    def test_a_main_checkout_behind_main_is_reported_with_the_command_that_updates_it(self):
        self.fall_behind()
        result = self.run_check()
        self.assertEqual(result.code, 1)
        self.assertIn("is on main at", result.out)
        self.assertIn("1 commit(s) behind origin/main", result.out)
        self.assertIn("skills, subagents, settings or MCP servers differ", result.out)
        self.assertIn(f"git -C {self.main} merge --ff-only origin/main", result.out)

    def test_harness_files_that_did_not_change_are_not_called_different(self):
        self.fall_behind("docs/note.md")
        result = self.run_check()
        self.assertEqual(result.code, 1)
        self.assertNotIn("differ from main", result.out)

    def test_it_reports_the_main_checkout_when_run_from_a_worktree(self):
        self.fall_behind()
        worktree = self.main.parent / "worktree"
        self.git("worktree", "add", "--quiet", "-b", "feature/x", str(worktree), "origin/main")
        self.use(worktree)
        result = self.run_check()
        self.assertEqual(result.code, 1)
        self.assertIn(f"The main checkout {self.main} is on main", result.out)

    def test_a_checkout_with_changes_or_on_another_branch_is_not_to_be_moved(self):
        self.fall_behind()
        (self.main / ".claude/skills/one/SKILL.md").write_text("edited", encoding="utf-8")
        dirty = self.run_check()
        self.git("checkout", "--quiet", "--force", "-b", "feature/y")
        branch = self.run_check()
        for result in (dirty, branch):
            self.assertEqual(result.code, 1)
            self.assertIn("do not move it", result.out)
            self.assertNotIn("merge --ff-only", result.out)

    def test_without_an_origin_main_there_is_nothing_to_compare(self):
        self.assertEqual(self.run_check().code, 0)

    def test_the_hook_prints_the_same_text_and_never_fails_the_session(self):
        self.fall_behind()
        result = self.run_check("--hook")
        self.assertEqual(result.code, 0)
        self.assertIn("1 commit(s) behind origin/main", result.out)

    def test_the_hook_says_nothing_when_the_checkout_is_current_or_git_cannot_be_read(self):
        self.git("update-ref", "refs/remotes/origin/main", "HEAD")
        self.assertEqual(self.run_check("--hook"), support.Result(0, "", ""))
        self.use(self.main.parent)  # not a repository
        self.assertEqual(self.run_check("--hook"), support.Result(0, "", ""))
        self.assertEqual(self.run_check().code, 2)


if __name__ == "__main__":
    unittest.main()
