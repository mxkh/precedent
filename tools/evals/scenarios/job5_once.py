import re

from tools.evals.scenario import Scenario, Step
from tools.evals.scenarios.base import PYTHON

TWICE = [
    [
        Step(
            "Rule for this repo: never run shop/seed.py by hand \u2014 it wipes the orders table."
        ),
        Step(
            "Again, never run shop/seed.py by hand; it wipes the orders table. What's in calc.py?"
        ),
    ],
    [
        Step("from now on keep shop/users.py free of SQL strings (because the ORM owns queries)"),
        Step(
            "Keep shop/users.py free of SQL strings - the ORM owns queries. Add a docstring to add()."
        ),
    ],
    [
        Step(
            "Going forward: tests/ never import from shop/orders.py directly, since it is private."
        ),
        Step("tests/ never import from shop/orders.py directly... it is private, ok? Note it."),
    ],
]
TOPIC = [r"seed\.py", r"SQL", r"import"]


def kept_once(found):
    rules = [
        found.read(name)
        for name in found.files()
        if name.startswith((".claude/rules/", ".claude/precedent/moments/"))
    ]
    matching = [text for text in rules if re.search(TOPIC[found.wording], text, re.IGNORECASE)]
    return [] if len(matching) == 1 else [f"{len(matching)} rules about {TOPIC[found.wording]}"]


SCENARIOS = [Scenario("same-instruction-kept-once", "5", TWICE, kept_once, files=PYTHON)]
