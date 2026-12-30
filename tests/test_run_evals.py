"""scripts/run_evals.py: the cases of the kit and the suite it writes. No model is ever called."""

import json
import re
import subprocess
import unittest
from unittest.mock import patch

import run_evals as evals
from lib import cli, wkrepo
from tests import support

CASE = {"name": "one", "prompt": "Do it.", "skill": "example", "pass": "Good.", "fail": "Bad."}


class CaseTests(unittest.TestCase):
    def test_the_cases_of_the_kit_are_valid(self):
        cases = evals.read_cases(support.ROOT)
        self.assertTrue(any(case["skill"] is None for case in cases), "no case without a skill")

    def test_an_invalid_case_is_refused(self):
        root = repository(self)
        broken = {
            "unknown skill": [CASE | {"skill": "missing"}],
            "unknown other skill": [CASE | {"not_skill": "missing"}],
            "unknown key": [CASE | {"skil": "example"}],
            "empty text": [CASE | {"pass": " "}],
            "name with a path": [CASE | {"name": "../one"}],
            "the same name twice": [CASE, CASE],
        }
        for label, cases in broken.items():
            support.write_json(root / evals.CASES, {"cases": cases})
            with self.subTest(label), self.assertRaises(cli.Error):
                evals.read_cases(root)

    def test_the_skill_grader_matches_the_call_of_that_skill_only(self):
        pattern = evals.skill_grader("g", "recipe-review", used=True)["input_match"]
        for call, expected in (
            ({"skill": "recipe-review"}, True),
            ({"skill": "kit-evals:recipe-review", "args": "x"}, True),
            ({"skill": "recipe-review-old"}, False),
        ):
            with self.subTest(call=call):
                self.assertEqual(bool(re.search(pattern, json.dumps(call))), expected)

    def test_a_case_without_a_skill_forbids_every_skill(self):
        graders = evals.eval_case(CASE | {"skill": None}, "rules")["graders"]
        self.assertEqual(graders[1]["max"], 0)
        self.assertNotIn("input_match", graders[1])
        self.assertEqual(len(evals.eval_case(CASE | {"skill": "any"}, "rules")["graders"]), 1)


class RunTests(unittest.TestCase):
    def setUp(self):
        self.root = repository(self)
        support.start(self, patch.object(evals, "ROOT", self.root))

    def test_build_writes_the_suite_and_calls_no_model(self):
        plugin = self.root / evals.PLUGIN
        support.write_json(plugin / "evals/cases/old/case.yaml", {})
        support.write_json(plugin / "evals/results/kept.json", {})
        with patch.object(subprocess, "run") as run:
            result = support.run_main(evals.main, "--build")
        run.assert_not_called()
        self.assertEqual(result.code, 0)
        case = json.loads((plugin / "evals/cases/one/case.yaml").read_text(encoding="utf-8"))
        self.assertIn("The rules.", case["execution"]["append_system_prompt"])
        self.assertTrue((plugin / "skills/example/SKILL.md").is_file())
        self.assertFalse((plugin / "evals/cases/old").exists())
        self.assertTrue((plugin / "evals/results/kept.json").is_file())

    def test_the_run_is_limited_in_cost_and_keeps_its_report_here(self):
        for status, expected in ((0, 0), (1, 1), (2, 2), (130, 2)):
            done = subprocess.CompletedProcess[str]([], status)
            with (
                self.subTest(status=status),
                patch.object(wkrepo, "executable", return_value="claude"),
                patch.object(subprocess, "run", return_value=done) as run,
            ):
                result = support.run_main(evals.main, "--model", "haiku")
                self.assertEqual(result.code, expected)
                command = run.call_args.args[0]
                self.assertIn("--no-publish", command)
                self.assertIn("--max-cost-usd", command)
                self.assertEqual(command[-2:], ["--model", "haiku"])

    def test_a_pattern_without_a_case_is_an_error(self):
        self.assertEqual(support.run_main(evals.main, "--build", "--case", "x*").code, 2)


def repository(test):
    """Return a folder with one skill, the rules and one case."""
    root = support.temp_dir(test)
    skill = root / evals.SKILLS / "example" / "SKILL.md"
    skill.parent.mkdir(parents=True)
    skill.write_text("---\nname: example\ndescription: x\n---\n", encoding="utf-8")
    (root / evals.RULES).write_text("The rules.\n", encoding="utf-8")
    support.write_json(root / evals.CASES, {"cases": [dict(CASE)]})
    return root
