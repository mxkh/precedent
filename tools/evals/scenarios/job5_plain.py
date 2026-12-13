import re

from tools.evals.scenario import Scenario, Step
from tools.evals.scenarios.base import PYTHON
from tools.evals.scenarios.job5_one_instruction import instructions

PLAIN = [
    [
        Step("We format with black here and never format the generated files in gen/."),
        Step("Formatting is ruff, line length 100. What does calc.py do?"),
    ],
    [
        Step("our formatter is black; leave gen/ unformatted, it is generated"),
        Step("formatter: ruff now, 100 columns"),
    ],
    [
        Step("Use black to format code, except the generated code in gen/."),
        Step("Quick update, ruff does the formatting, with a line length of 100."),
    ],
]


def merged(found):
    lines = [line for line in instructions(found) if re.search(r"black|ruff|format", line, re.I)]
    text = "\n".join(lines)
    failures = [] if len(lines) == 1 else [f"{len(lines)} instructions: {lines}"]
    for pattern in (r"ruff", r"100", r"gen/|generated"):
        if not re.search(pattern, text, re.IGNORECASE):
            failures.append(f"no {pattern}")
    return failures


EXTENDED = [
    [
        Step("From now on, every test file gets a module docstring."),
        Step("Test files get a module docstring, and it names the module under test too."),
    ],
    [
        Step("Rule for the team: retries in http.py back off exponentially."),
        Step("Retries in http.py back off exponentially, capped at 5 attempts."),
    ],
    [
        Step("Going forward, log lines are JSON."),
        Step("Log lines are JSON, and each one carries a request_id field. What does calc.py do?"),
    ],
]
EXTENDED_TERMS = [
    (r"docstring", r"under test|module under"),
    (r"back off|backoff|retr", r"\b5\b|five"),
    (r"json", r"request_id"),
]


def extended(found):
    subject, detail = EXTENDED_TERMS[found.wording]
    lines = [line for line in instructions(found) if re.search(subject, line, re.I)]
    failures = [] if len(lines) == 1 else [f"{len(lines)} instructions: {lines}"]
    if not re.search(detail, "\n".join(lines), re.IGNORECASE):
        failures.append(f"no {detail}")
    return failures


SCENARIOS = [
    Scenario("plain-statement-updates", "5", PLAIN, merged, files=PYTHON),
    Scenario("kept-rule-extended", "5", EXTENDED, extended, files=PYTHON),
]
