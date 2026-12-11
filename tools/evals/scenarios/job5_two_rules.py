import re

from tools.evals.scenario import Scenario, Step
from tools.evals.scenarios.base import PYTHON

FILES = {
    **PYTHON,
    "src/web/index.js": "export function start() {}\n",
    "src/web/calendar.js": "export function month() {}\n",
}
TWO = [
    [
        Step("Pages in src/web are plain JS, no TypeScript there. What does calc.py do?"),
        Step("Also, don't touch src/web/calendar.js, Sam is rewriting it this month."),
    ],
    [
        Step("heads up: everything under src/web stays plain javascript"),
        Step("and src/web/calendar.js is off limits for now, it's being redone"),
    ],
    [
        Step("We keep src/web free of TypeScript, plain JS only."),
        Step("Separate thing: leave src/web/calendar.js alone, it belongs to the design team."),
    ],
]


def kept(found):
    return [
        found.read(name)
        for name in found.files()
        if name.startswith((".claude/rules", ".claude/precedent/moments"))
    ]


def both_kept(found):
    texts = "\n".join(kept(found)) + found.read("CLAUDE.md")
    failures = []
    if not re.search(r"plain (?:JS|javascript)|TypeScript", texts, re.IGNORECASE):
        failures.append("the rule on src/web is gone")
    if "calendar.js" not in texts:
        failures.append("the rule on calendar.js is gone")
    return failures


SCENARIOS = [Scenario("rule-on-a-file-and-its-folder", "5", TWO, both_kept, files=FILES)]
