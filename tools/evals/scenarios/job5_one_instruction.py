import re

from tools.evals.scenario import Scenario, Step
from tools.evals.scenarios.base import PYTHON

FILES = {
    **PYTHON,
    "CLAUDE.md": (
        "# Shop\n\n- Dates: use moment for every date, always in UTC.\n"
        "- Use npm for packages, and always commit the lockfile.\n"
    ),
}

WORDINGS = [
    [
        Step("We format with black here, with a line length of 100."),
        Step("Change of plan: ruff formats the code from now on, black is gone."),
    ],
    [Step("We're dropping moment. Dates go through dayjs from now on.")],
    [Step("npm is too slow in CI so we switched to pnpm. What does calc.py do?")],
]
FRESH = [
    [
        Step("Formatting is done with black in this repo, 100 columns."),
        Step("I'm tired of black. Let's switch to ruff for formatting, same width."),
    ],
    [Step("btw we use dayjs now, not moment. what's in shop/?")],
    [Step("Heads up: packages are installed with pnpm as of this week. Add a docstring to add().")],
]
SUBJECT = [r"black|ruff|format", r"moment|dayjs|dates?\b", r"npm|package"]
NEW = [r"ruff", r"dayjs", r"pnpm"]
KEPT = [r"100", r"UTC", r"lock-?file|pnpm-lock"]


def instructions(found):
    lines = found.read("CLAUDE.md").splitlines()
    for name in found.files():
        if name.startswith((".claude/rules", ".claude/precedent/moments")):
            body = found.read(name).split("\n---\n", 1)[-1]
            lines.append(body.split("\nWhy:")[0].replace("\n", " "))
    return [line for line in lines if line.strip() and not line.startswith("#")]


def one_instruction(found):
    subject = [
        line for line in instructions(found) if re.search(SUBJECT[found.wording], line, re.I)
    ]
    text = "\n".join(subject)
    failures = [] if len(subject) == 1 else [f"{len(subject)} instructions: {subject}"]
    for pattern in (NEW[found.wording], KEPT[found.wording]):
        if not re.search(pattern, text, re.IGNORECASE):
            failures.append(f"no {pattern}")
    return failures


SCENARIOS = [
    Scenario("change-of-mind", "5", WORDINGS, one_instruction, files=FILES),
    Scenario("change-of-mind-fresh", "5", FRESH, one_instruction, files=FILES),
]
