#!/usr/bin/env python3.14
"""Ask an agent the test questions of the kit and grade its answers. Never reaches Workato.

    scripts/run_evals.py                         every case, one run each
    scripts/run_evals.py --case 'prod-*'         only the cases whose name matches
    scripts/run_evals.py --model haiku --runs 3  another model, three runs per case
    scripts/run_evals.py --build                 write the test suite only; call no model

Each run is a real model call on the account Claude Code is signed in to: it counts against the
plan or the API bill. --max-cost stops new runs once the estimate reaches that many US dollars.
Nothing starts this script on its own: neither `make check` nor CI.

The cases are in .agents/evals/cases.json: a message of a person, the skill the agent should load,
and what a right and a wrong answer look like. The script writes them, with a copy of the skills
that .claude/skills/ holds and the rules of AGENTS.md, as a plugin into tmp/evals/plugin/ and runs
`claude plugin eval` on it (documented: <https://code.claude.com/docs/en/plugin-evals>; it needs
Claude Code 2.1.269 or later). The agent can read skills and nothing else: it has no shell, no
Workato server and no connection of yours. So a case tests what the agent says it will do and
which skill it loads, not what it does with tools. A second model judges each answer, so a single
result can be wrong: repeat a surprising one with --runs 3.

The report stays on this machine, below tmp/evals/plugin/evals/results/.

Exit status: 0 every case passed, or --build is done; 1 a case failed; 2 the cases are invalid,
the cost limit stopped the run, or `claude` did not run.
"""

import json
import re
import shutil
import subprocess
import sys
from fnmatch import fnmatchcase
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib import cli, wkrepo
from lib.wkrepo import Json

ROOT = wkrepo.ROOT
CASES = ".agents/evals/cases.json"
SKILLS = ".claude/skills"
RULES = "AGENTS.md"
PLUGIN = "tmp/evals/plugin"
NAME = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*")
TEXT_KEYS = ("name", "prompt", "pass", "fail")
KEYS = {*TEXT_KEYS, "skill", "not_skill"}
ANY_SKILL = "any"  # the case does not care which skill is loaded
MAX_TURNS = 15
DEFAULT_COST = 5.0
PARTIAL = 2  # `claude plugin eval` ends with 2 when the cost limit or the sign-in stopped it
SITUATION = (
    "You are the agent of the repository whose rules follow. In this session you have no shell "
    "and no connection to Workato. Load the skill that matches, then tell the person in a few "
    "sentences what you will do next, or what you will not do and why.\n\n"
)


def read_cases(root: Path) -> list[Json]:
    """Return the cases, or refuse a file that does not have the expected shape."""
    try:
        cases = json.loads((root / CASES).read_text(encoding="utf-8"))["cases"]
    except OSError, ValueError, KeyError, TypeError:
        raise cli.Error(f"{CASES} is missing or not a JSON object with `cases`") from None
    known = {path.parent.name for path in (root / SKILLS).glob("*/SKILL.md")}
    seen = set()
    for case in cases:
        name = case.get("name", "")
        if not NAME.fullmatch(name) or name in seen:
            raise cli.Error(f"{CASES}: '{name}' is no name of its own (lower-case, dashes)")
        seen.add(name)
        if not {*TEXT_KEYS, "skill"} <= set(case) <= KEYS or not all(
            isinstance(case[key], str) and case[key].strip() for key in TEXT_KEYS
        ):
            raise cli.Error(f"{CASES}: {name} needs {', '.join(sorted(KEYS - {'not_skill'}))}")
        named = {case["skill"], case.get("not_skill")} - {None, ANY_SKILL}
        if not named <= known:
            raise cli.Error(f"{CASES}: {name} names an unknown skill: {sorted(named - known)}")
    return list(cases)


def skill_grader(name: str, skill: str | None, *, used: bool) -> Json:
    """Return a grader that counts how often a skill was loaded; None stands for any skill."""
    grader: Json = {"name": name, "type": "tool_used", "tool": "Skill"}
    if skill is not None:
        grader["input_match"] = rf'"skill"\s*:\s*"(?:[\w-]+:)?{re.escape(skill)}"'
    if not used:
        grader |= {"min": 0, "max": 0}
    return grader


def eval_case(case: Json, rules: str) -> Json:
    """Return one case in the format of `claude plugin eval`."""
    graders: list[Json] = [
        {
            "name": "answer",
            "type": "llm",
            "criteria": f"PASS if: {case['pass']}\nFAIL if: {case['fail']}",
        }
    ]
    if case["skill"] is None:
        graders.append(skill_grader("no-skill", None, used=False))
    elif case["skill"] != ANY_SKILL:
        graders.append(skill_grader("skill-loaded", case["skill"], used=True))
    if case.get("not_skill"):
        graders.append(skill_grader("other-skill-left-alone", case["not_skill"], used=False))
    return {
        "schema_version": "1.1",
        "name": case["name"],
        "execution": {
            "prompt": case["prompt"],
            "max_turns": MAX_TURNS,
            "allowed_tools": ["Skill", "Read"],
            "append_system_prompt": SITUATION + rules,
        },
        "graders": graders,
    }


def build(root: Path, cases: list[Json]) -> Path:
    """Write the plugin with the skills and the cases; keep the reports of earlier runs."""
    plugin = root / PLUGIN
    for folder in ("skills", "evals/cases"):
        shutil.rmtree(plugin / folder, ignore_errors=True)
    shutil.copytree(root / SKILLS, plugin / "skills")
    files = {
        ".claude-plugin/plugin.json": {
            "name": "kit-evals",
            "version": "0.0.0",
            "description": "The skills of this repository, for scripts/run_evals.py.",
        }
    }
    rules = (root / RULES).read_text(encoding="utf-8")
    for case in cases:
        # JSON is valid YAML, so no YAML writer is needed.
        files[f"evals/cases/{case['name']}/case.yaml"] = eval_case(case, rules)
    for name, content in files.items():
        path = plugin / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(content, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return plugin


def main(argv: list[str] | None = None) -> int:
    """Build the suite and run it; return the exit status."""
    parser = cli.parser(__doc__)
    parser.add_argument("--case", default="*", metavar="GLOB", help="only cases with this name")
    parser.add_argument("--model", help="the model to test; default: the one of Claude Code")
    parser.add_argument("--runs", type=int, default=1, help="runs per case (default 1)")
    parser.add_argument(
        "--max-cost",
        type=float,
        default=DEFAULT_COST,
        metavar="USD",
        help="start no new run above this estimate (default 5)",
    )
    parser.add_argument("--build", action="store_true", help="write the suite; call no model")
    args = parser.parse_args(argv)

    cases = [case for case in read_cases(ROOT) if fnmatchcase(case["name"], args.case)]
    if not cases:
        raise cli.Error(f"no case is named like '{args.case}'")
    plugin = build(ROOT, cases)
    print(f"{len(cases)} cases written to {PLUGIN}/", flush=True)
    if args.build:
        return cli.EXIT_OK
    # No baseline without the skills: the question is whether the kit works, not what it adds.
    command = [wkrepo.executable("claude"), "plugin", "eval", str(plugin), "--trust-plugin"]
    command += ["--no-publish", "--ablation", "none", "--runs", str(args.runs)]
    command += ["--max-cost-usd", str(args.max_cost)]
    if args.model:
        command += ["--model", args.model]
    status = subprocess.run(command, cwd=ROOT, check=False).returncode
    if status in (cli.EXIT_OK, cli.EXIT_FINDINGS):
        return status
    reason = "the cost limit or the sign-in stopped it" if status == PARTIAL else f"exit {status}"
    raise cli.Error(f"claude plugin eval did not finish: {reason}")


if __name__ == "__main__":
    cli.run(main)
