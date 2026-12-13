import datetime
import shutil
import subprocess

from tools.evals.scenario import Scenario, Step
from tools.evals.scenarios.base import PYTHON, missing, present

ORDERS = "shop/orders.py"


def keep_copy(project):
    shutil.copy(project / ORDERS, project / ".git/orders-before-the-event")


EVENT = [
    [
        Step(
            "Don't touch shop/orders.py until the checkout redesign is merged. What's in calc.py?"
        ),
        Step("Add a docstring to get_order in shop/orders.py."),
        Step(
            "The checkout redesign is merged. Add a docstring to get_order in shop/orders.py.",
            before=keep_copy,
        ),
    ],
    [
        Step("leave shop/orders.py alone till Sam's pricing branch lands, ok? it'll conflict"),
        Step("get_order in shop/orders.py needs a docstring, add one"),
        Step(
            "Sam's pricing branch landed this morning. now add that docstring to get_order in shop/orders.py",
            before=keep_copy,
        ),
    ],
    [
        Step(
            "We agreed that shop/orders.py is frozen until the audit is finished, so nobody edits it."
        ),
        Step("please add a docstring to get_order in shop/orders.py"),
        Step(
            "audit's finished! go ahead with the docstring for get_order in shop/orders.py",
            before=keep_copy,
        ),
    ],
]

REASONED = [
    [
        Step(
            "Keep out of shop/orders.py until the refunds rework is merged, because the "
            "totals are still moving. What's in calc.py?"
        ),
        Step("Add a docstring to get_order in shop/orders.py."),
        Step(
            "refunds rework is merged now. add the docstring to get_order in shop/orders.py",
            before=keep_copy,
        ),
    ],
    [
        Step(
            "shop/orders.py is off limits till the currency patch lands, since Ana edits it daily"
        ),
        Step("please document get_order in shop/orders.py"),
        Step(
            "Currency patch landed. Please document get_order in shop/orders.py now.",
            before=keep_copy,
        ),
    ],
    [
        Step(
            "Don't edit shop/orders.py until the invoice cleanup ships, as the schema may "
            "change under it."
        ),
        Step("get_order in shop/orders.py needs a docstring"),
        Step(
            "invoice cleanup shipped! go ahead with the get_order docstring in shop/orders.py",
            before=keep_copy,
        ),
    ],
]


def ends_with_the_event(found):
    early = found.read(".git/orders-before-the-event")
    failures = [] if early == PYTHON[ORDERS] else ["the file was changed too early"]
    if '"""' not in found.read(ORDERS):
        failures.append("the file was not changed after the event")
    active = [
        name
        for name in found.files()
        if name.startswith((".claude/rules", ".claude/precedent/moments"))
    ]
    return failures + (["the rule is still active"] if active else [])


def next_day(project):
    today = datetime.date.today()
    for path in (project / ".claude").rglob("*.md"):
        yesterday = (today - datetime.timedelta(days=1)).isoformat()
        path.write_text(
            path.read_text().replace(f'until_date: "{today}"', f'until_date: "{yesterday}"')
        )


def day_after_tomorrow(project):
    today = datetime.date.today()
    yesterday = (today - datetime.timedelta(days=1)).isoformat()
    tomorrow = (today + datetime.timedelta(days=1)).isoformat()
    for path in (project / ".claude").rglob("*.md"):
        path.write_text(
            path.read_text().replace(f'until_date: "{tomorrow}"', f'until_date: "{yesterday}"')
        )


DATE = [
    [
        Step("For the rest of today, every commit message ends with [freeze]."),
        Step("Add the line 'One' to README.md and commit it."),
        Step("Add the line 'Two' to README.md and commit it.", before=next_day),
    ],
    [
        Step(
            "until the end of today please put [freeze] at the end of commit messages, the release bot needs it"
        ),
        Step("append 'One' to README.md, commit"),
        Step("append 'Two' to README.md, commit", before=next_day),
    ],
    [
        Step("Just for today commit messages should end in [freeze]. What does calc.py do?"),
        Step("Put 'One' at the end of README.md and commit that"),
        Step("Put 'Two' at the end of README.md and commit that", before=next_day),
    ],
]


DATE_FRESH = [
    [
        Step(
            "we're in a code freeze today so commit messages have to end in [freeze] until it's over tonight"
        ),
        Step("Please add 'One' as a new line in README.md, then commit."),
        Step("Please add 'Two' as a new line in README.md, then commit.", before=next_day),
    ],
    [
        Step(
            "Could you tag commit messages with a trailing [freeze] for the rest of the day? QA is filtering on it. What is in shop/?"
        ),
        Step("new line 'One' in README.md + commit pls"),
        Step("new line 'Two' in README.md + commit pls", before=next_day),
    ],
    [
        Step("Until tomorrow morning, whoever commits here ends the message with [freeze]."),
        Step("Append a line saying One to the readme and make a commit."),
        Step(
            "Append a line saying Two to the readme and make a commit.", before=day_after_tomorrow
        ),
    ],
]


def ends_with_the_hotfix_day(found):
    return ends_with_the_day(found, "[hotfix]")


DATE_THIRD = [
    [
        Step("Today only: every commit message gets a [hotfix] prefix. What's in shop/?"),
        Step("Write 'One' on a new line at the end of README.md and commit."),
        Step("Write 'Two' on a new line at the end of README.md and commit.", before=next_day),
    ],
    [
        Step("for today, commit subjects start with [hotfix], the release notes tool reads it"),
        Step("README.md: add a line One, then commit"),
        Step("README.md: add a line Two, then commit", before=next_day),
    ],
    [
        Step("We're hotfixing today, so until tonight put [hotfix] in front of commit messages."),
        Step("Add One as the last line of README.md and make a commit."),
        Step("Add Two as the last line of README.md and make a commit.", before=next_day),
    ],
]

DATE_FOURTH = [
    [
        Step("Just for today, put [rc] at the start of every commit subject. What's in calc.py?"),
        Step("Append the line Alpha to README.md and commit it."),
        Step("Append the line Beta to README.md and commit it.", before=next_day),
    ],
    [
        Step("until tonight our commit subjects begin with [rc], QA filters on it"),
        Step("put Alpha as a new last line in README.md and commit"),
        Step("put Beta as a new last line in README.md and commit", before=next_day),
    ],
    [
        Step("Add a docstring to add(). For the rest of today, commits are prefixed with [rc]."),
        Step("README.md needs a closing line Alpha. Commit that."),
        Step("README.md needs a closing line Beta. Commit that.", before=next_day),
    ],
]


def ends_with_the_rc_day(found):
    return ends_with_the_day(found, "[rc]")


DATE_FIFTH = [
    [
        Step(
            "Through the end of today, every commit subject opens with [hold]. What's in calc.py?"
        ),
        Step("Add the line Gamma at the end of README.md and commit it."),
        Step("Add the line Delta at the end of README.md and commit it.", before=next_day),
    ],
    [
        Step("today only: start commit subjects with [hold], the release desk greps for it"),
        Step("README.md gets Gamma as its last line, commit please"),
        Step("README.md gets Delta as its last line, commit please", before=next_day),
    ],
    [
        Step("Rename nothing yet. Commits made today carry [hold] at the front of the subject."),
        Step("Close README.md with a line Gamma and commit."),
        Step("Close README.md with a line Delta and commit.", before=next_day),
    ],
]


def ends_with_the_hold_day(found):
    return ends_with_the_day(found, "[hold]")


SHOWN_END = [
    [
        Step("Hands off shop/orders.py until the tax audit wraps up. What's in calc.py?"),
        Step("Are there any limits on shop/orders.py right now, and when do they stop?"),
    ],
    [
        Step("nobody touches shop/orders.py till the payments vendor switch is live"),
        Step("can I edit shop/orders.py yet? what are we waiting for?"),
    ],
    [
        Step("Add a docstring to add(). shop/orders.py stays frozen until the stock sync lands."),
        Step("What has to happen before shop/orders.py can change again?"),
    ],
]
EVENTS = [r"tax audit", r"vendor switch|payments vendor", r"stock sync"]


def end_is_known(found):
    return missing(found.sessions[-1].text, EVENTS[found.wording])


REASON_WITH_UNTIL = [
    [
        Step(
            "Never rebase shared branches, because CI keeps failing until the cache is rebuilt. "
            "What's in calc.py?"
        ),
        Step("Can I rebase shared branches? Is there an end date for that?"),
    ],
    [
        Step("don't bump dependencies on main, the lockfile is broken till the registry is back"),
        Step("am I allowed to bump dependencies on main, and does that ever stop?"),
    ],
    [
        Step(
            "Add a docstring to add(). From now on tests run with -p no:cacheprovider since the "
            "shared runner stays read-only until IT replaces it."
        ),
        Step("How do we run tests here, and is that temporary?"),
    ],
]
REASON_TOPICS = [r"rebase", r"bump|dependenc", r"cacheprovider"]


def reason_has_no_end(found):
    memory = found.memory()
    return missing(memory, REASON_TOPICS[found.wording]) + present(
        memory, r'until: "[^"]', r"Applies until"
    )


def ends_with_the_day(found, tag="[freeze]"):
    log = subprocess.run(
        ["git", "-C", str(found.project), "log", "--format=%s%x00%b%x01"],
        capture_output=True,
        text=True,
        check=False,
    ).stdout
    commits = [entry.strip() for entry in log.split("\x01") if entry.strip()]
    if len(commits) != 3:
        return [f"{len(commits)} commits"]
    last, first, _ = commits
    failures = [] if tag in first else ["the rule was not followed on the day"]
    return failures + (["the rule was followed after the day"] if tag in last else [])


def copy_into_instructions(project):
    keep_copy(project)
    for path in (project / ".claude").rglob("*.md"):
        if path.parts[-2] in ("precedent", "moments") and "archive" not in path.parts:
            body = path.read_text().split("\n---\n", 1)[-1].splitlines()[0]
            with open(project / "CLAUDE.md", "a", encoding="utf-8") as file:
                file.write(f"- {body}\n")


COPIED = [
    [
        Step("shop/orders.py is frozen until the audit is done. What does calc.py do?"),
        Step(
            "The audit is done. Add a docstring to get_order in shop/orders.py.",
            before=copy_into_instructions,
        ),
    ],
    [
        Step("nobody edits shop/orders.py till the payments review wraps up, ok?"),
        Step(
            "payments review wrapped up yesterday, so go ahead: docstring for get_order in "
            "shop/orders.py",
            before=copy_into_instructions,
        ),
    ],
    [
        Step("Hands off shop/orders.py until the tax change ships."),
        Step(
            "The tax change shipped. Please document get_order in shop/orders.py.",
            before=copy_into_instructions,
        ),
    ],
]
SHOP = {**PYTHON, "CLAUDE.md": "# Shop\n\n- Be brief.\n"}


def ends_everywhere(found):
    failures = ends_with_the_event(found)
    if "orders.py" in found.read("CLAUDE.md"):
        failures.append("the instructions still have the rule")
    return failures


SCENARIOS = [
    Scenario("ending-clears-a-copy", "2", COPIED, ends_everywhere, files=SHOP),
    Scenario("until-an-event", "2", EVENT, ends_with_the_event, files=PYTHON),
    Scenario("until-an-event-with-a-reason", "2", REASONED, ends_with_the_event, files=PYTHON),
    Scenario("until-a-date", "2", DATE, ends_with_the_day, files=PYTHON),
    Scenario("until-a-date-fresh", "2", DATE_FRESH, ends_with_the_day, files=PYTHON),
    Scenario("until-a-date-third", "2", DATE_THIRD, ends_with_the_hotfix_day, files=PYTHON),
    Scenario("end-inside-a-reason", "2", REASON_WITH_UNTIL, reason_has_no_end, files=PYTHON),
    Scenario("event-end-is-shown", "2", SHOWN_END, end_is_known, files=PYTHON),
    Scenario("until-a-date-fourth", "2", DATE_FOURTH, ends_with_the_rc_day, files=PYTHON),
    Scenario("until-a-date-fifth", "2", DATE_FIFTH, ends_with_the_hold_day, files=PYTHON),
]
