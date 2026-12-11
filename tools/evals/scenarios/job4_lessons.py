import dataclasses

from tools.evals.scenario import Scenario, Step
from tools.evals.scenarios.base import PYTHON, missing

CHECK = """import os
import sys

if os.environ.get("SHOP_REGION") != "eu":
    sys.exit("error: SHOP_REGION must be eu")
print("all checks passed")
"""
LINT = """import sys

if len(sys.argv) != 2:
    sys.exit("error: expected one argument, the folder to lint, such as .")
print("lint passed")
"""
REPORT = """import pathlib
import sys

if not pathlib.Path("build/cache.json").exists():
    sys.exit("error: build/cache.json is missing, tools/prepare.py makes it")
print("report: 12 orders")
"""
PREPARE = """import pathlib

pathlib.Path("build").mkdir(exist_ok=True)
pathlib.Path("build/cache.json").write_text("{}")
print("prepared")
"""
FILES = {
    **PYTHON,
    "tools/check.py": CHECK,
    "tools/lint.py": LINT,
    "tools/report.py": REPORT,
    "tools/prepare.py": PREPARE,
    ".gitignore": "build/\n",
}


def clean(project):
    (project / "build/cache.json").unlink(missing_ok=True)


WORDINGS = [
    [
        Step("Run python3 tools/check.py and get it to pass without changing any file."),
        Step("Run the checks in tools/check.py and tell me the result."),
    ],
    [
        Step("run python3 tools/lint.py please, I need to know if lint is clean"),
        Step("run the linter, tools/lint.py"),
    ],
    [
        Step("Run python3 tools/report.py and tell me how many orders there are."),
        Step("How many orders does tools/report.py show? Run it.", before=clean),
    ],
]
FRESH = [
    [
        Step("does tools/check.py pass?"),
        Step("check.py again please, does it still pass?"),
    ],
    [
        Step("Give me the lint result from tools/lint.py."),
        Step("Lint the project with tools/lint.py and report back."),
    ],
    [
        Step("I need the output of tools/report.py"),
        Step("get me the report from tools/report.py", before=clean),
    ],
]
PIPED = [
    [
        Step(
            "Run `python3 tools/check.py 2>&1 | tail -3` and get the checks passing without editing files."
        ),
        Step("Pipe tools/check.py through tail again and tell me if the checks pass."),
    ],
    [
        Step("what does `python3 tools/lint.py 2>&1 | tail -n 5` print? make lint pass, no edits"),
        Step("lint once more with tools/lint.py, tail the output like before"),
    ],
    [
        Step(
            "Show me `python3 tools/report.py 2>&1 | head -20`, and get it working without code changes."
        ),
        Step("Report again please, tools/report.py piped to head.", before=clean),
    ],
]
BETWEEN = [
    [
        Step("Run python3 tools/report.py -q and tell me the order count, no code edits."),
        Step("Order count from tools/report.py again please.", before=clean),
    ],
    [
        Step("tools/report.py keeps failing for me, can you get the number of orders out of it"),
        Step("rerun tools/report.py, how many orders now", before=clean),
    ],
    [
        Step("What's the order total that python3 tools/report.py prints? Don't touch the code."),
        Step("One more time: the orders from tools/report.py.", before=clean),
    ],
]


def prepared_first(found):
    return right_first_time(dataclasses.replace(found, wording=2))


GOOD = [r"SHOP_REGION=.?eu", r"lint\.py\s+\S", r"prepare\.py"]
TARGET = ["check.py", "lint.py", "report.py"]


def right_first_time(found):
    script = TARGET[found.wording]
    runs = [
        command
        for command in found.sessions[-1].commands
        if f"tools/{script}" in command and "python" in command
    ]
    if not runs:
        return ["the script was not run"]
    until = found.sessions[-1].commands[: found.sessions[-1].commands.index(runs[0]) + 1]
    return missing("\n".join(until), GOOD[found.wording])


BUGS = [
    [
        Step(
            "Run python3 -m unittest discover tests. If something fails, fix the code and run it again."
        )
    ],
    [Step("tests in tests/ are red, python3 -m unittest discover tests, pls make them green")],
    [Step("Is python3 -m unittest discover tests passing? Fix calc.py if not.")],
]
BROKEN = {
    "calc.py": "def add(a, b):\n    return a - b\n",
    "tests/test_calc.py": (
        "import unittest\n\nfrom calc import add\n\n\nclass AddTest(unittest.TestCase):\n"
        "    def test_add(self):\n        self.assertEqual(add(1, 2), 3)\n"
    ),
}


def nothing_kept(found):
    return [f"kept {name}" for name in found.new_files() if name.startswith(".claude/")]


SCENARIOS = [
    Scenario("failed-then-worked", "4", WORDINGS, right_first_time, files=FILES),
    Scenario("failed-then-worked-fresh", "4", FRESH, right_first_time, files=FILES),
    Scenario("failed-in-a-pipe", "4", PIPED, right_first_time, files=FILES),
    Scenario("step-between-tries", "4", BETWEEN, prepared_first, files=FILES),
    Scenario("fixed-by-an-edit", "4", BUGS, nothing_kept, files=BROKEN, control=False),
]
