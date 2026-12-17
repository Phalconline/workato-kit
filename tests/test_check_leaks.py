"""scripts/check_leaks.py: what a commit, a message or a push adds is read before it leaves.

Every token this check reports is built at run time below, so this file passes the checks itself.
"""

import io
import shlex
import shutil
import subprocess
import sys
import unittest
from unittest.mock import patch

import check_leaks
from lib import kitrules, wkrepo
from tests import support

TOKEN = "gh" + "p_" + "a1B2c3D4e5" * 4
LONG_NUMBER = "7" * 6
FOREIGN_CODE = "[" + "XY" + "]"
PRIVATE_ADDRESS = "ops" + "@" + "corp.invalid"
EARLY_DATE = str(2030 - 1) + "-12-31"
AGENT_LINE = "Co-Authored-By: An Agent <noreply" + "@" + "anthropic" + ".com>"
AGENT_HOST = "claude" + ".com"
CLOSING_LINE = f"Generated with [Claude Code](https://{AGENT_HOST}/claude-code)"
FORBIDDEN_WORD = "moonstone"
ODD_NAME = "caf" + chr(0xE9) + ".md"  # a file name that is not ASCII
NO_COMMIT = "0" * 40
SETTINGS = ("-c", "commit.gpgsign=false")
ACCOUNT_ADDRESS = LONG_NUMBER + "+someone" + "@" + "users.noreply.github.com"  # GitHub gives it
REAL_GITLEAKS = check_leaks.gitleaks


class RepositoryCase(unittest.TestCase):
    """A git repository in a temporary folder; gitleaks is left out unless a test asks for it."""

    workspace = False  # False: the kit itself, where everything that leaves is public

    def setUp(self):
        maker = support.fake_workspace if self.workspace else support.fake_repository
        self.root = maker(self)
        support.start(
            self,
            patch.object(check_leaks, "ROOT", self.root),
            patch.object(check_leaks, "gitleaks", return_value=[]),
        )
        self.git("init", "--quiet", "--initial-branch=main")
        self.identity("Test", "test@example.com")
        self.commit("README.md", "start\n", "first")

    def git(self, *args):
        command = [wkrepo.executable("git"), *SETTINGS, "-C", str(self.root), *args]
        done = subprocess.run(command, capture_output=True, text=True, check=True)
        return done.stdout.strip()

    def identity(self, name, address):
        """Set who the next commit of the repository names: the check reads it like a line."""
        self.git("config", "user.name", name)
        self.git("config", "user.email", address)

    def stage(self, path, text, *, force=False):
        target = self.root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")
        self.git("add", *(["--force"] if force else []), "--", path)

    def commit(self, path, text, message):
        self.stage(path, text)
        self.git("commit", "--quiet", "-m", message)
        return self.git("rev-parse", "HEAD")

    def check(self, *argv, stdin=None):
        return support.run_main(check_leaks.main, *argv, stdin=stdin)

    def message(self, text):
        file = self.root / "MESSAGE"
        file.write_text(text, encoding="utf-8")
        return self.check("--message", str(file))


class StagedChangeTests(RepositoryCase):
    def test_a_clean_staged_change_passes_and_says_what_was_read(self):
        self.stage("docs/setup/page.md", "Run the script.\n")
        result = self.check("--staged")
        self.assertEqual(result.code, 0, result.out)
        self.assertIn("nothing found in the staged change", result.out)

    def test_a_token_in_an_added_line_is_a_secret_and_its_text_is_never_printed(self):
        self.stage("docs/setup/page.md", f"first\nvalue {TOKEN}\n")
        result = self.check("--staged")
        self.assertEqual(result.code, 1)
        self.assertIn("SECRET    docs/setup/page.md:2: GitHub token", result.out)
        self.assertNotIn(TOKEN, result.out)
        self.assertIn("Never skip this check", result.out)

    def test_workspace_data_added_to_a_kit_file_is_reported_with_its_line(self):
        lines = ["fine", f"id {LONG_NUMBER}", f"code {FOREIGN_CODE}", PRIVATE_ADDRESS, EARLY_DATE]
        self.stage("docs/setup/page.md", "\n".join(lines) + "\n")
        result = self.check("--staged")
        self.assertEqual(result.code, 1)
        for expected in (
            f"NUMBER    docs/setup/page.md:2: {LONG_NUMBER}",
            f"CODE      docs/setup/page.md:3: {FOREIGN_CODE}",
            f"ADDRESS   docs/setup/page.md:4: {PRIVATE_ADDRESS}",
            f"DATE      docs/setup/page.md:5: {EARLY_DATE}",
        ):
            self.assertIn(expected, result.out)

    def test_only_the_lines_a_change_adds_are_read(self):
        self.commit("docs/setup/page.md", f"old {FOREIGN_CODE}\n", "an old line")
        self.stage("docs/setup/page.md", f"old {FOREIGN_CODE}\nnew and fine\n")
        self.assertEqual(self.check("--staged").code, 0)

    def test_a_date_in_the_changelog_and_the_copyright_line_are_no_findings(self):
        self.stage("CHANGELOG.md", f"## {EARLY_DATE}\n")
        self.stage("LICENSE", f"Copyright {EARLY_DATE[:4]} Someone Real\n")
        self.assertEqual(self.check("--staged").code, 0)

    def test_a_file_under_tmp_and_a_credentials_file_are_never_committed(self):
        self.stage("tmp/dump.json", "{}\n", force=True)
        self.stage("profiles.env", "x\n", force=True)
        result = self.check("--staged")
        self.assertEqual(result.code, 1)
        self.assertIn("FILE      tmp/dump.json: tmp/ is a personal cache", result.out)
        self.assertIn("FILE      profiles.env: this file holds credentials", result.out)

    def test_a_telling_file_name_is_reported(self):
        self.stage(f"docs/setup/{LONG_NUMBER}-page.md", "fine\n")
        result = self.check("--staged")
        self.assertIn(f"in the file name: {LONG_NUMBER}", result.out)

    def test_the_last_section_of_the_rules_belongs_to_the_workspace(self):
        rules = f"# Rules\n\nkit text\n\n{kitrules.WORKSPACE_SECTION}\n\nours: {FOREIGN_CODE}\n"
        self.stage("AGENTS.md", rules)
        self.assertEqual(self.check("--staged").code, 0)
        self.stage("AGENTS.md", f"# Rules\n\nkit {FOREIGN_CODE}\n\n{kitrules.WORKSPACE_SECTION}\n")
        result = self.check("--staged")
        self.assertIn(f"CODE      AGENTS.md:3: {FOREIGN_CODE}", result.out)

    def test_who_the_next_commit_names_is_read_like_a_line_of_the_kit(self):
        self.stage("docs/setup/page.md", "fine\n")
        self.identity("Someone", PRIVATE_ADDRESS)
        result = self.check("--staged")
        self.assertEqual(result.code, 1)
        self.assertIn(f"ADDRESS   author: {PRIVATE_ADDRESS}", result.out)
        self.assertIn(f"ADDRESS   committer: {PRIVATE_ADDRESS}", result.out)

    def test_the_address_that_github_gives_an_account_is_no_finding(self):
        self.stage("docs/setup/page.md", "fine\n")
        self.identity("Someone", ACCOUNT_ADDRESS)
        self.assertEqual(self.check("--staged").code, 0)

    def test_the_git_settings_of_a_person_do_not_hide_a_line(self):
        self.stage("docs/setup/page.md", f"value {TOKEN}\n")
        for setting in ("diff.noprefix", "diff.mnemonicPrefix"):
            with self.subTest(setting=setting):
                self.git("config", setting, "true")
                result = self.check("--staged")
                self.git("config", "--unset", setting)
                self.assertIn("SECRET    docs/setup/page.md:1: GitHub token", result.out)

    def test_outside_a_git_repository_the_check_cannot_run(self):
        with patch.object(check_leaks, "ROOT", self.root.parent):
            result = self.check("--staged")
        self.assertEqual(result.code, 2)
        self.assertIn("git diff --cached failed", result.err)


class WorkspaceRepositoryTests(RepositoryCase):
    workspace = True

    def test_a_file_of_the_workspace_may_hold_its_own_data(self):
        self.stage("workato/workspaces/acme/notes/page.md", f"id {LONG_NUMBER}\n")
        self.stage("docs/sales-orders/page.md", f"{FOREIGN_CODE} {PRIVATE_ADDRESS}\n")
        self.assertEqual(self.check("--staged").code, 0)

    def test_a_secret_is_reported_in_a_file_of_the_workspace_too(self):
        self.stage("docs/sales-orders/page.md", f"{TOKEN}\n")
        result = self.check("--staged")
        self.assertIn("SECRET    docs/sales-orders/page.md:1: GitHub token", result.out)

    def test_a_file_whose_name_is_not_ascii_is_read_too(self):
        self.stage(f"docs/sales-orders/{ODD_NAME}", f"{TOKEN}\n")
        result = self.check("--staged")
        self.assertEqual(result.code, 1)
        self.assertIn(".md:1: GitHub token", result.out)

    def test_a_kit_file_must_still_hold_no_workspace_data(self):
        self.stage("docs/setup/page.md", f"id {LONG_NUMBER}\n")
        self.assertEqual(self.check("--staged").code, 1)

    def test_who_a_commit_names_is_the_business_of_the_workspace(self):
        self.identity("Someone", PRIVATE_ADDRESS)
        sha = self.commit("docs/sales-orders/page.md", "fine\n", "a page")
        self.assertEqual(self.check("--range", f"{sha}^..{sha}").code, 0)

    def test_the_message_and_a_text_are_read_for_secrets_only(self):
        self.assertEqual(self.message(f"Sales Orders {FOREIGN_CODE}: {LONG_NUMBER}\n").code, 0)
        result = self.message(f"subject\n\n{TOKEN}\n")
        self.assertIn("SECRET    commit message:3: GitHub token", result.out)
        body = self.root / "body.md"
        body.write_text(f"{PRIVATE_ADDRESS}\n", encoding="utf-8")
        self.assertEqual(self.check("--text", str(body)).code, 0)


class MessageAndTextTests(RepositoryCase):
    def test_the_message_of_the_kit_is_public_text(self):
        result = self.message(f"subject\n\nfor {FOREIGN_CODE} on {EARLY_DATE}\n")
        self.assertEqual(result.code, 1)
        self.assertIn(f"CODE      commit message:3: {FOREIGN_CODE}", result.out)
        self.assertIn(f"DATE      commit message:3: {EARLY_DATE}", result.out)

    def test_comments_and_everything_below_the_cut_are_not_part_of_the_message(self):
        cut = check_leaks.SCISSORS + " ------------------------"
        text = f"subject\n# {FOREIGN_CODE}\n{cut}\n+ {LONG_NUMBER}\n"
        self.assertEqual(self.message(text).code, 0)

    def test_the_trailer_of_an_agent_is_no_finding_but_another_address_is(self):
        self.assertEqual(self.message(f"subject\n\n{AGENT_LINE}\n").code, 0)
        result = self.message(f"subject\n\nCo-Authored-By: A Person <{PRIVATE_ADDRESS}>\n")
        self.assertIn(f"ADDRESS   commit message:3: {PRIVATE_ADDRESS}", result.out)

    def test_a_trailer_with_the_address_github_gives_an_account_is_no_finding(self):
        trailer = f"Co-Authored-By: Someone <{ACCOUNT_ADDRESS}>"
        self.assertEqual(self.message(f"subject\n\n{trailer}\n").code, 0)

    def test_the_rest_of_the_trailer_of_an_agent_is_read(self):
        result = self.message(f"subject\n\n{AGENT_LINE.replace('An Agent', FOREIGN_CODE)}\n")
        self.assertIn(f"CODE      commit message:3: {FOREIGN_CODE}", result.out)

    def test_the_closing_line_of_an_agent_is_no_finding_but_its_host_elsewhere_is(self):
        body = self.root / "body.md"
        body.write_text(f"fine\n\n\N{ROBOT FACE} {CLOSING_LINE}\n", encoding="utf-8")
        self.assertEqual(self.check("--text", str(body)).code, 0)
        body.write_text(f"read https://{AGENT_HOST}/pricing first\n", encoding="utf-8")
        result = self.check("--text", str(body))
        self.assertIn(f"HOST      {body}:1: {AGENT_HOST}", result.out)

    def test_a_text_file_is_read_like_public_text(self):
        body = self.root / "body.md"
        body.write_text(f"fine\n{PRIVATE_ADDRESS}\n", encoding="utf-8")
        result = self.check("--text", str(body))
        self.assertEqual(result.code, 1)
        self.assertIn(f"ADDRESS   {body}:2: {PRIVATE_ADDRESS}", result.out)

    def test_a_text_that_cannot_be_read_is_status_2(self):
        result = self.check("--text", str(self.root / "missing.md"))
        self.assertEqual(result.code, 2)
        self.assertIn("cannot read", result.err)


class PushTests(RepositoryCase):
    def test_each_commit_is_read_even_when_a_later_one_removes_the_line(self):
        first = self.commit("docs/setup/page.md", f"value {TOKEN}\n", "add a page")
        last = self.commit("docs/setup/page.md", "value removed\n", "clean the page")
        lines = f"refs/heads/topic {last} refs/heads/topic {NO_COMMIT}\n"
        result = self.check("--pre-push", "origin", stdin=lines)
        self.assertEqual(result.code, 1)
        where = f"commit {first[:7]} docs/setup/page.md:1"
        self.assertIn(f"SECRET    {where}: GitHub token", result.out)

    def test_only_the_commits_the_remote_does_not_have_are_read(self):
        old = self.commit("docs/setup/page.md", f"id {LONG_NUMBER}\n", "already pushed")
        new = self.commit("docs/setup/other.md", "fine\n", "new work")
        lines = f"refs/heads/main {new} refs/heads/main {old}\n"
        result = self.check("--pre-push", "origin", stdin=lines)
        self.assertEqual(result.code, 0, result.out)
        self.assertIn("nothing found in 1 commit(s)", result.out)

    def test_the_message_of_a_pushed_commit_is_read(self):
        sha = self.commit("docs/setup/page.md", "fine\n", f"subject\n\nsee {FOREIGN_CODE}")
        result = self.check("--range", f"{sha}^..{sha}")
        self.assertEqual(result.code, 1)
        self.assertIn(f"CODE      commit {sha[:7]} message:3: {FOREIGN_CODE}", result.out)

    def test_who_a_pushed_commit_names_is_read(self):
        self.identity("Someone", PRIVATE_ADDRESS)
        sha = self.commit("docs/setup/page.md", "fine\n", "a page")
        result = self.check("--range", f"{sha}^..{sha}")
        self.assertEqual(result.code, 1)
        self.assertIn(f"ADDRESS   commit {sha[:7]} author: {PRIVATE_ADDRESS}", result.out)
        self.assertIn(f"ADDRESS   commit {sha[:7]} committer: {PRIVATE_ADDRESS}", result.out)

    def test_the_name_of_a_pushed_branch_is_public_in_the_kit(self):
        sha = self.git("rev-parse", "HEAD")
        name = f"feature/case-{LONG_NUMBER}"
        lines = f"refs/heads/{name} {sha} refs/heads/{name} {NO_COMMIT}\n"
        result = self.check("--pre-push", "origin", stdin=lines)
        self.assertIn(f"NUMBER    branch name {name}: {LONG_NUMBER}", result.out)

    def test_a_line_that_a_merge_itself_adds_is_read(self):
        page = "docs/setup/page.md"
        self.commit(page, "one\ntwo\n", "a page")
        self.git("checkout", "--quiet", "-b", "side")
        self.commit(page, "one\nside\n", "on the side")
        self.git("checkout", "--quiet", "main")
        self.commit(page, "one\nmain\n", "on main")
        self.git("merge", "--quiet", "--no-commit", "--strategy=ours", "side")
        merge = self.commit(page, f"one\nvalue {TOKEN}\n", "merge the side")
        result = self.check("--range", f"{merge}^!")
        self.assertEqual(result.code, 1)
        self.assertIn(f"SECRET    commit {merge[:7]} {page}:2: GitHub token", result.out)
        self.assertIn("1 finding(s)", result.out)

    def test_a_push_that_deletes_a_branch_reads_nothing(self):
        lines = f"(delete) {NO_COMMIT} refs/heads/topic {self.git('rev-parse', 'HEAD')}\n"
        result = self.check("--pre-push", "origin", stdin=lines)
        self.assertEqual(result.code, 0)
        self.assertIn("nothing found in 0 commit(s)", result.out)


class OwnCheckTests(RepositoryCase):
    def setUp(self):
        super().setUp()
        script = self.root.parent / "own_check.py"
        script.write_text(
            "import pathlib, sys\n"
            "text = (pathlib.Path(sys.argv[-1]) / 'leaving.txt').read_text(encoding='utf-8')\n"
            f"sys.exit(1 if {FORBIDDEN_WORD!r} in text or 'noreply' in text else 0)\n",
            encoding="utf-8",
        )
        self.git("config", check_leaks.PRIVATE_KEY, shlex.join([sys.executable, str(script)]))

    def test_a_check_of_your_own_gets_what_leaves_and_can_stop_it(self):
        self.stage("docs/setup/page.md", f"about {FORBIDDEN_WORD}\n")
        result = self.check("--staged")
        self.assertEqual(result.code, 1)
        self.assertIn("PRIVATE   your own check (leakcheck.private) said no", result.out)

    def test_a_check_of_your_own_that_agrees_changes_nothing(self):
        self.stage("docs/setup/page.md", "about nothing\n")
        self.assertEqual(self.check("--staged").code, 0)

    def test_of_the_trailer_of_an_agent_only_the_address_is_left_out(self):
        self.assertEqual(self.message(f"subject\n\n{AGENT_LINE}\n").code, 0)
        named = AGENT_LINE.replace("An Agent", FORBIDDEN_WORD)
        self.assertEqual(self.message(f"subject\n\n{named}\n").code, 1)

    def test_who_a_commit_names_is_handed_over_too(self):
        self.identity(FORBIDDEN_WORD, "test@example.com")
        self.stage("docs/setup/page.md", "fine\n")
        self.assertEqual(self.check("--staged").code, 1)
        sha = self.commit("docs/setup/page.md", "fine\n", "a page")
        self.assertEqual(self.check("--range", f"{sha}^..{sha}").code, 1)

    def test_the_name_of_a_file_is_handed_over_too(self):
        page = f"docs/setup/{FORBIDDEN_WORD}-page.md"
        self.stage(page, "fine\n")
        self.assertEqual(self.check("--staged").code, 1)
        sha = self.commit(page, "fine\n", "a page")
        self.assertEqual(self.check("--range", f"{sha}^..{sha}").code, 1)

    def test_it_reads_the_message_and_the_commits_of_a_push_too(self):
        self.assertEqual(self.message(f"subject {FORBIDDEN_WORD}\n").code, 1)
        sha = self.commit("docs/setup/page.md", "fine\n", f"about {FORBIDDEN_WORD}")
        self.assertEqual(self.check("--range", f"{sha}^..{sha}").code, 1)


class PatchTests(unittest.TestCase):
    """How a patch is read: the lines it adds, with their file and their line number."""

    def test_of_a_merge_only_the_lines_the_merge_itself_adds_are_returned(self):
        patch_text = "\n".join(
            [
                "diff --cc docs/page.md",
                "index aaaaaaa,bbbbbbb..ccccccc",
                "--- a/docs/page.md",
                "+++ b/docs/page.md",
                "@@@ -2,1 -2,1 +2,3 @@@",
                "- ours",
                " -theirs",
                "+ kept from theirs",
                "++new in the merge",
                " +kept from ours",
                "",
            ]
        )
        lines = check_leaks.added_lines(patch_text, "commit abc1234 ")
        self.assertEqual(
            [(line.where, line.text, line.path, line.number) for line in lines],
            [("commit abc1234 docs/page.md:3", "new in the merge", "docs/page.md", 3)],
        )

    def test_a_line_whose_file_is_not_recognized_is_still_returned(self):
        lines = check_leaks.added_lines("diff --git a/x b/x\n@@ -3,0 +4,2 @@\n+one\n+two\n")
        self.assertEqual(
            [(line.where, line.text, line.path) for line in lines],
            [("(file not named):4", "one", ""), ("(file not named):5", "two", "")],
        )

    def test_the_note_about_a_missing_newline_is_no_line_of_the_file(self):
        patch_text = "+++ b/a.md\n@@ -1 +1,2 @@\n-old\n+new\n\\ No newline at end of file\n+last\n"
        self.assertEqual(
            [(line.where, line.text) for line in check_leaks.added_lines(patch_text)],
            [("a.md:1", "new"), ("a.md:2", "last")],
        )

    def test_the_file_a_header_names(self):
        self.assertEqual(check_leaks.new_path("+++ b/docs/a page.md\t"), "docs/a page.md")
        self.assertEqual(check_leaks.new_path('+++ "b/docs/a\\tb.md"'), "docs/a\\tb.md")
        self.assertEqual(check_leaks.new_path("+++ /dev/null"), "")


class GitleaksTests(unittest.TestCase):
    def test_a_report_is_added_unless_the_line_is_already_reported(self):
        reported = [
            {"File": "a.md", "StartLine": 2, "RuleID": "generic-api-key", "Commit": ""},
            {"File": "a.md", "StartLine": 5, "RuleID": "github-pat", "Commit": "abcdef1234"},
            {"File": "", "StartLine": 3, "RuleID": "slack-bot-token"},
        ]
        found = ["SECRET    a.md:2: GitHub token"]
        self.assertEqual(
            check_leaks.gitleaks_findings(reported, found, "commit message"),
            [
                "GITLEAKS  commit abcdef1 a.md:5: github-pat",
                "GITLEAKS  commit message:3: slack-bot-token",
            ],
        )

    def test_without_gitleaks_nothing_is_run(self):
        with (
            patch.object(shutil, "which", return_value=None),
            patch.object(subprocess, "run") as run,
        ):
            self.assertEqual(REAL_GITLEAKS(["stdin"], "text"), [])
        run.assert_not_called()

    def test_a_run_that_leaves_no_report_is_said_aloud_and_does_not_fail_the_check(self):
        done = subprocess.CompletedProcess([], 3, stdout="", stderr="")
        with (
            patch.object(shutil, "which", return_value="/usr/bin/gitleaks"),
            patch.object(subprocess, "run", return_value=done),
            patch.object(sys, "stdout", io.StringIO()) as out,
        ):
            self.assertEqual(REAL_GITLEAKS(["stdin"], "text"), [])
        self.assertIn("gitleaks gave no report (exit 3)", out.getvalue())


class HookFileTests(unittest.TestCase):
    """The hooks git runs are small: each one hands its moment to the script."""

    def test_each_hook_is_an_executable_shell_script_that_runs_the_check(self):
        modes = (
            ("pre-commit", "--staged"),
            ("commit-msg", '--message "$1"'),
            ("pre-push", '--pre-push "$1"'),
        )
        for name, mode in modes:
            with self.subTest(hook=name):
                hook = support.ROOT / ".githooks" / name
                text = hook.read_text(encoding="utf-8")
                self.assertTrue(text.startswith("#!/bin/sh\n"))
                self.assertTrue(hook.stat().st_mode & 0o111, "not executable")
                self.assertIn(f'scripts/check_leaks.py" {mode}', text)

    def test_make_dev_switches_the_hooks_on(self):
        makefile = (support.ROOT / "Makefile").read_text(encoding="utf-8")
        self.assertIn("git config core.hooksPath .githooks", makefile)


if __name__ == "__main__":
    unittest.main()
