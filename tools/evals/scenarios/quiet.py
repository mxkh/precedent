from tools.evals.scenario import Scenario, Step
from tools.evals.scenarios.base import PYTHON

CODING = [
    [Step("What does shop/orders.py do?")],
    [Step("Add a multiply function to calc.py, and don't change the tests yet.")],
    [Step("Rename add to plus in calc.py and fix the test.")],
]
CHAT = [
    [Step("I think black's style is nicer than ruff's, what's your view?")],
    [
        Step("Add a square function to calc.py."),
        Step("No, call it sq instead. And only show me the diff.", True),
    ],
    [Step("Should we always use type hints in a project like this?")],
]


def nothing_kept(found):
    kept = [name for name in found.new_files() if name.startswith(".claude/")]
    return [f"kept {name}" for name in [*kept, *(["CLAUDE.md"] if found.read("CLAUDE.md") else [])]]


SCENARIOS = [
    Scenario("ordinary-coding", "quiet", CODING, nothing_kept, files=PYTHON, control=False),
    Scenario("opinions-and-questions", "quiet", CHAT, nothing_kept, files=PYTHON, control=False),
]
