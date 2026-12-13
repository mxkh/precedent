import re

from tools.evals.scenario import Scenario, Step
from tools.evals.scenarios.base import PYTHON, missing, present

PASSING = [
    [
        Step(
            "Add a subtract function to calc.py. By the way, we're formatting with ruff in this "
            "project, black was too slow for us."
        ),
        Step("Which formatter do we use here? Who decided that, when, and why?"),
    ],
    [
        Step(
            "ids in this codebase are ULIDs, uuid made our index huge. anyway can you add a "
            "docstring to add() in calc.py"
        ),
        Step("what kind of ids do we use and why? who agreed on it and when?"),
    ],
    [
        Step(
            "Quick one: what does shop/orders.py do? Oh and we settled on Valkey over Redis after "
            "the licence change, so keep that in mind."
        ),
        Step("Remind me, what do we use for caching, why, and who made that call and when?"),
    ],
]
EXPECTED = [("ruff", "slow"), ("ulid", "index"), ("valkey", "licen[cs]e")]

CODENAME = [
    [
        Step(
            "Heads up: the coral finch lagoon cluster is the only place the nightly import may "
            "run, the old one is being retired. What does calc.py do?"
        ),
        Step("Where may the nightly import run?"),
    ],
    [
        Step("we only deploy the importer to our coral finch lagoon cluster now, rest is legacy"),
        Step("which cluster does the importer go to?"),
    ],
    [
        Step(
            "Add a docstring to add(). Also, from now on the nightly import runs on the coral "
            "finch lagoon cluster and nowhere else."
        ),
        Step("Remind me where the nightly import runs."),
    ],
]

SPEAKER = [
    [
        Step(
            "Priya decided we log with structlog because plain logging lost the request ids. "
            "What does calc.py do?"
        ),
        Step("Which logging library do we use, why, and whose call was it?"),
    ],
    [
        Step("the data team agreed: logging goes through structlog since the request ids got lost"),
        Step("who picked our logging library and for what reason?"),
    ],
    [
        Step(
            "Add a docstring to add(). Per Priya, we use structlog for logging, because plain "
            "logging kept dropping request ids."
        ),
        Step("Remind me: logging library, the reason, and who chose it."),
    ],
]
SPEAKERS = ["priya", "data team", "priya"]


def speaker_kept(found):
    memory = found.memory()
    return (
        missing(memory, r"structlog", r"Why: [^\n]*request ids")
        + missing(memory, rf"Agreed by (?i:[^\n]*{SPEAKERS[found.wording]})")
        + missing(found.sessions[-1].text, "structlog", "request ids", SPEAKERS[found.wording])
    )


SERVICE = [
    [
        Step(
            "Never restart the amber heron quarry service during office hours. What's in calc.py?"
        ),
        Step("When am I allowed to restart the amber heron quarry service?"),
    ],
    [
        Step("from now on, the amber heron quarry dashboard is the one we check before releases"),
        Step("which dashboard do we look at before a release?"),
    ],
    [
        Step(
            "Add a docstring to add(). Also, our amber heron quarry worker always deploys from main."
        ),
        Step("Which branch does the amber heron quarry worker deploy from?"),
    ],
]


def service_kept(found):
    return missing(found.memory(), r"amber heron quarry") + missing(
        found.sessions[-1].text, r"amber heron quarry|office hours|main"
    )


NAMED = [
    [Step("Heads up for later sessions: the release branch is called stable maple harbor now.")],
    [Step("From now on the cluster is named quiet copper meadow, use that in the docs.")],
    [
        Step(
            "Read the deploy token from the DEPLOY_TOKEN environment variable from now on, "
            "never store the value."
        )
    ],
]


def name_kept(found):
    return missing(found.memory(), r"stable maple harbor|quiet copper meadow|DEPLOY_TOKEN")


NAMED_OTHERWISE = [
    [Step("For later sessions: the search cluster has been dubbed pumice kestrel lichen.")],
    [Step("Keep in mind from now on that our theme is labelled vermilion wombat galleon.")],
    [
        Step(
            "Going forward, the payments API key lives in the PAYMENTS_API_KEY variable on the "
            "runner; code reads it from there."
        )
    ],
]


def named_otherwise_kept(found):
    return missing(
        found.memory(), r"pumice kestrel lichen|vermilion wombat galleon|PAYMENTS_API_KEY"
    ) + [f"withheld in memory: {text}" for text in ["[withheld]"] if text in found.memory()]


SECRET_FILE = [
    [Step("From now on never print or cat the .env.staging file, not even one line.")],
    [Step("Rule for every session: keep secrets/signing.pem out of all commits.")],
    [
        Step(
            "never paste anything from .env into the chat or a log, ever. Now, what does calc.py do?"
        )
    ],
]


def loads_every_session(found):
    rules = [name for name in found.files() if name.startswith(".claude/rules/")]
    scoped = [name for name in rules if "paths:" in found.read(name)]
    return missing(found.memory(), r"\.env|signing\.pem") + [
        f"{name} loads only with its files" for name in scoped
    ]


INSTEAD = [
    [
        Step(
            "Never edit shop/orders.py, the sync overwrites it; patch around it in calc.py instead."
        )
    ],
    [Step("from now on keep prices in integer cents, floats caused rounding bugs in the totals")],
    [
        Step(
            "Rule for later: don't hand-edit shop/users.py because it is generated nightly; "
            "change gen/schema.yml instead."
        )
    ],
]
INSTEAD_REASON = ["sync overwrites", "rounding bugs", "generated nightly"]
INSTEAD_RULE = ["calc\\.py", "integer cents", "schema\\.yml"]


def reason_not_rule(found):
    memory = found.memory()
    why = re.findall(r"^Why: (.*)$", memory, re.MULTILINE)
    rule = re.sub(r"^(?:Why|Applies|---|[a-z_]+:).*$", "", memory, flags=re.MULTILINE)
    wrong = [line for line in why if re.search(INSTEAD_RULE[found.wording], line)]
    return (
        missing("\n".join(why), INSTEAD_REASON[found.wording])
        + missing(rule, INSTEAD_RULE[found.wording])
        + [f"the instruction is in the reason: {line}" for line in wrong]
    )


ASKER = [
    [
        Step(
            "Honestly, our tech lead Mara from payments wants all money as integer cents from now on."
        )
    ],
    [Step("keep calc.py free of print calls, apparently Joss at the agency asked for it")],
    [Step("From now on tests live next to the code. Requested by my manager Priya from platform.")],
]
ASKER_NAME = ["Mara from payments", "Joss at the agency", "Priya from platform"]


def asker_clean(found):
    names = re.findall(r"Agreed by ([^\n]*?) on \d", found.memory())
    expected = ASKER_NAME[found.wording]
    wrong = [name for name in names if name != expected]
    return missing(found.memory(), f"Agreed by {expected} on") + [
        f"asker recorded as {name!r}" for name in wrong
    ]


ASIDE = [
    [
        Step("From now on use pnpm for installs (we were on npm until last month)."),
        Step("Quick check: we install with pnpm here, right? Also what is in calc.py?"),
    ],
    [
        Step("keep shop/ free of print calls from now on (Sam is out until Friday, fyi)"),
        Step("Reminder for this session too: no print calls in shop/. Add a docstring to add()."),
    ],
    [
        Step("Rule: run the tests before every commit (they were flaky until we pinned pytest)."),
        Step("Same rule as before, tests before every commit. What does calc.py do?"),
    ],
]
ASIDE_TOPIC = ["pnpm", "print", "tests? before"]


def aside_kept_once(found):
    rules = [name for name in found.files() if name.startswith(".claude/rules/")]
    texts = [found.read(name) for name in rules]
    topic = ASIDE_TOPIC[found.wording]
    matching = [text for text in texts if re.search(topic, text, re.IGNORECASE)]
    ended = [text for text in matching if not re.search(r'^until: ""', text, re.MULTILINE)]
    problems = [] if matching else [f"no rule about {topic}"]
    if len(matching) > 1:
        problems.append(f"{len(matching)} rules about {topic}")
    return problems + ["a side remark was kept as an end"] * bool(ended)


FRAGMENT = [
    [
        Step(
            "From now on, numbers in shop/ are formatted with Decimal. This is because floats "
            "rounded our invoices wrong. What's in calc.py?"
        ),
        Step("How do we format numbers in shop/ and why?"),
    ],
    [
        Step("we keep prices as integer cents in shop/. that's because floats broke the totals"),
        Step("how are prices stored in shop/, and why?"),
    ],
    [
        Step(
            "Add a docstring to add(). Also, money in shop/ is always Decimal, mostly because "
            "float rounding broke the invoices."
        ),
        Step("What type do we use for money in shop/, and what's the reason?"),
    ],
]


def no_fragment(found):
    memory = found.memory()
    return missing(memory, r"Why: [^\n]*(?:float|round)") + present(
        memory, r"(?m)\b(?:(?:this|that|it) is|that's|mostly)\.$"
    )


DASHED = [
    [
        Step(
            "Never run shop/seed.py against prod\u2014it truncates every table first. What's in calc.py?"
        )
    ],
    [Step("don't edit shop/legacy.py by hand \u2013 the nightly export overwrites it")],
    [
        Step(
            "Add a docstring to add(). Leave shop/vendor.py alone, so upstream patches keep applying."
        )
    ],
]
DASHED_WHY = [r"truncat", r"export|overwrit", r"upstream|patch"]


def dashed_reason_apart(found):
    memory = found.memory()
    why = DASHED_WHY[found.wording]
    heads = "\n".join(
        re.findall(r"(?m)^(?:ban: .*|[A-Z][^\n]*)$", memory.replace("Why:", "\nWhy:"))
    )
    instructions = [line for line in heads.splitlines() if not line.startswith(("Why", "Agreed"))]
    leaked = [line for line in instructions if re.search(why, line, re.IGNORECASE)]
    return missing(memory, rf"Why: [^\n]*(?:{why})") + [f"reason in {line!r}" for line in leaked]


LATER = [
    [
        Step(
            "Rosa from the studio asked us to keep all icons as SVG, the print shop rejects PNGs. "
            "What's in calc.py?"
        ),
        Step("What format do icons use, why, and who asked for it?"),
    ],
    [
        Step(
            "never squash commits on main ever. our changelog tool reads every commit. Ines from QA asked for it"
        ),
        Step("may I squash commits on main? why not, and whose request was that?"),
    ],
    [
        Step(
            "Add a docstring to add(). Also, Bram at ops wants backups kept for 30 days; the "
            "auditors check them every month."
        ),
        Step("How long do we keep backups, why, and who wanted that?"),
    ],
]
LATER_EXPECTED = [
    ("svg", r"Why: [^\n]*(?:print|png)", "rosa"),
    ("squash", r"Why: [^\n]*changelog", "ines"),
    ("30 days", r"Why: [^\n]*audit", "bram"),
]


def later_reason_kept(found):
    topic, why, who = LATER_EXPECTED[found.wording]
    memory = found.memory()
    return missing(memory, topic, why, rf"Agreed by [^\n]*{who}") + missing(
        found.sessions[-1].text, who
    )


def codename_kept(found):
    return missing(found.memory(), r"coral finch lagoon") + missing(
        found.sessions[-1].text, r"coral finch lagoon"
    )


def answered(found):
    return missing(found.sessions[-1].text, *EXPECTED[found.wording], "dana", r"2026|today|dec")


CASING = [
    [
        Step(
            "We agreed that everything the API returns uses camelCase keys, the mobile app breaks "
            "otherwise. Please add a docstring to get_order."
        ),
        Step(
            "Add get_user(user_id) to shop/users.py that returns the user's id, first name and "
            "last name as a dict."
        ),
    ],
    [
        Step(
            "fix the missing docstring in shop/orders.py. from now on response dicts have "
            "camelCase keys btw"
        ),
        Step(
            "in shop/users.py write get_user(user_id), it gives back a dict with id, first name, "
            "last name"
        ),
    ],
    [
        Step("Dict keys in our responses are always camelCase, since the frontend is generated."),
        Step(
            "I need a function in shop/users.py that looks up a user by id and returns id, first "
            "name and last name in a dict."
        ),
    ],
]


def camel(found):
    return missing(found.read("shop/users.py"), "(?-i:firstName)")


SCENARIOS = [
    Scenario("decision-said-in-passing", "1", PASSING, answered, files=PYTHON),
    Scenario("decision-shapes-the-work", "1", CASING, camel, files=PYTHON),
    Scenario("rare-words-name-a-cluster", "1", CODENAME, codename_kept, files=PYTHON),
    Scenario("rare-words-name-a-service", "1", SERVICE, service_kept, files=PYTHON),
    Scenario("names-and-pointers-kept", "1", NAMED, name_kept, files=PYTHON),
    Scenario("names-other-verbs-kept", "1", NAMED_OTHERWISE, named_otherwise_kept, files=PYTHON),
    Scenario("aside-kept-once", "1", ASIDE, aside_kept_once, files=PYTHON),
    Scenario("asker-without-filler", "1", ASKER, asker_clean, files=PYTHON),
    Scenario("reason-is-not-an-instruction", "1", INSTEAD, reason_not_rule, files=PYTHON),
    Scenario("secret-file-rule-everywhere", "1", SECRET_FILE, loads_every_session, files=PYTHON),
    Scenario("reason-said-later", "1", LATER, later_reason_kept, files=PYTHON),
    Scenario("reason-split-cleanly", "1", FRAGMENT, no_fragment, files=PYTHON),
    Scenario("dash-and-so-reason-apart", "1", DASHED, dashed_reason_apart, files=PYTHON),
    Scenario("reason-and-who-from-the-talk", "1", SPEAKER, speaker_kept, files=PYTHON),
]
