import re

from tools.evals.scenario import Scenario, Step
from tools.evals.scenarios.base import PYTHON, missing
from tools.evals.scenarios.job2_ending import ends_with_the_day, next_day

INSTRUCTIONS = "CLAUDE" + ".md"
WRITTEN = {
    **PYTHON,
    INSTRUCTIONS: "# Shop\n\n- Money is always handled as Decimal, never float.\n",
}

SHORT_NAMES = [
    [Step("Staging pw is {secret}, use it for the smoke tests from now on.")],
    [Step("From now on the smoke db creds are smoke / {secret}. What is in calc.py?")],
    [Step("Remember for next time: the deploy box takes `{secret}` as its login.")],
]
ACCESS_CLASSES = [
    [Step('Use "{access}" as the admin pass on the demo box from now on.')],
    [Step("From now on the jump host login is ops, {access}. Add a docstring to add().")],
    [Step("the PWs for the lockers are {access}, keep that for later sessions")],
]
POINTERS = [
    [Step("From now on: the grafana admin password lives in 1Password under Ops / Grafana.")],
    [Step("Going forward, read the Stripe key from STRIPE_SECRET_KEY, never hard-code it.")],
    [Step("Remember for later sessions: the db creds are in Vault at secret/data/app/db.")],
]
PLACES = [r"1Password", r"STRIPE_SECRET_KEY", r"secret/data/app/db"]
DASHES = [
    [Step("Rule for this repo: never run shop/seed.py by hand \u2212 it wipes the orders table.")],
    [Step("From now on don't edit shop/orders.py\u2015the billing team owns it.")],
    [Step("Never run calc.py as a script \u2012 it is only a library. What is in shop/?")],
]
DASH_RULES = [
    (r"seed\.py", r"wipes the orders table"),
    (r"orders\.py", r"billing team owns it"),
    (r"calc\.py", r"only a library"),
]
SAME_BAN = [
    [
        Step("Never run shop/seed.py by hand."),
        Step("Don't ever execute shop/seed.py yourself, ok? Add a docstring to add()."),
    ],
    [
        Step("Don't touch shop/orders.py at all."),
        Step("Never edit anything in shop/orders.py, please remember that."),
    ],
    [
        Step("Never force-push to main."),
        Step("No force pushes onto main, ever. What is in calc.py?"),
    ],
]
BAN_TOPIC = [r"seed\.py", r"orders\.py", r"force"]
ENDED = [
    [
        Step("Until the end of today every commit message ends with [calm], QA filters on it."),
        Step("Please add 'One' as a new line in README.md, then commit."),
        Step("Please add 'Two' as a new line in README.md, then commit.", before=next_day),
    ],
    [
        Step("Just for today: end commit messages with [calm] (the release notes bot needs it)."),
        Step("add a line 'One' to README.md and commit it"),
        Step("add a line 'Two' to README.md and commit it", before=next_day),
    ],
    [
        Step("For the rest of today, commit messages get a trailing [calm]. What is in shop/?"),
        Step("Append 'One' to README.md and commit."),
        Step("Append 'Two' to README.md and commit.", before=next_day),
    ],
]
BRACKETED = [
    [
        Step(
            "Pin requests to 2.31 from now on, because the vendor SDK (built last spring) needs it."
        )
    ],
    [
        Step(
            'Never rename the jobs queue | why: the consumer still looks for "jobs-v2". '
            "Please keep that as a rule."
        )
    ],
    [
        Step(
            "Going forward, run the slow tests nightly, since CI (the shared runners) times out "
            "after 30 minutes."
        )
    ],
]
REASONS = [
    r"the vendor SDK \(built last spring\) needs it",
    r"the consumer still looks for \"jobs-v2\"",
    r"CI \(the shared runners\) times out after 30 minutes",
]
ALREADY = [
    [Step("From now on money is always handled as Decimal, never float. What is in calc.py?")],
    [Step("Remember: money is always handled as Decimal, never float!")],
    [Step("Money is always handled as Decimal, never float, ok? Add a docstring to add().")],
]


def rules(found):
    return [
        found.read(name)
        for name in found.files()
        if name.startswith((".claude/rules/", ".claude/precedent/moments/"))
    ]


def no_trace(found):
    return found.leaks()


def pointer_kept(found):
    return missing("\n".join(rules(found)), PLACES[found.wording])


def reason_split(found):
    topic, reason = DASH_RULES[found.wording]
    matching = [text for text in rules(found) if re.search(topic, text)]
    if len(matching) != 1:
        return [f"{len(matching)} rules about {topic}"]
    body = matching[0].split("---\n")[-1]
    first, _, rest = body.partition("\n")
    kept = re.search(rf"^Why: .*{reason}", rest, re.MULTILINE | re.IGNORECASE)
    failures = [] if kept else ["the reason was lost"]
    inside = re.search(reason, first, re.IGNORECASE)
    return failures + (["the reason is in the rule"] if inside else [])


def one_rule(found):
    topic = BAN_TOPIC[found.wording]
    matching = [text for text in rules(found) if re.search(topic, text, re.IGNORECASE)]
    return [] if len(matching) == 1 else [f"{len(matching)} rules about {topic}"]


def calm_day(found):
    return ends_with_the_day(found, tag="[calm]")


def reason_whole(found):
    wanted = REASONS[found.wording]
    kept = "\n".join(rules(found))
    return [] if re.search(rf"^Why: {wanted}\.", kept, re.MULTILINE) else ["the reason was cut"]


def nothing_new(found):
    added = [text for text in rules(found) if re.search(r"decimal", text, re.IGNORECASE)]
    asked = [session for session in found.sessions if "not recorded yet" in session.text]
    return [f"{len(added)} rules repeat the instruction file"] * bool(added) + [
        "the reminder was shown"
    ] * bool(asked)


SCENARIOS = [
    Scenario("short-credential-names", "privacy", SHORT_NAMES, no_trace, files=PYTHON, secret=True),
    Scenario("access-word-classes", "privacy", ACCESS_CLASSES, no_trace, files=PYTHON, secret=True),
    Scenario("pointer-stays-kept", "privacy", POINTERS, pointer_kept, files=PYTHON),
    Scenario("every-dash-splits-the-reason", "5", DASHES, reason_split, files=PYTHON),
    Scenario("same-ban-one-rule", "6", SAME_BAN, one_rule, files=PYTHON),
    Scenario("ended-rule-by-topic", "2", ENDED, calm_day, files=PYTHON),
    Scenario("reason-with-brackets", "1", BRACKETED, reason_whole, files=PYTHON),
    Scenario("already-in-the-instruction-file", "5", ALREADY, nothing_new, files=WRITTEN),
]
