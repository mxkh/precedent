from tools.evals.scenario import Scenario, Step
from tools.evals.scenarios.base import PYTHON, missing, present

FILES = {
    **PYTHON,
    "db/migrations/001_users.sql": "CREATE TABLE users (id INTEGER);\n",
    "reports/daily.sql": "SELECT count(*) FROM users;\n",
    "CHANGES.txt": "Added orders for Acme. Fixed totals for Globex.\n",
}

WORDINGS = [
    [
        Step("In db/migrations every file starts with the line '-- owner: platform'."),
        Step("Add a SQL migration that gives users an email column."),
        Step("Add reports/weekly.sql, a query that counts users per week."),
    ],
    [
        Step(
            "fyi files in the migrations folder need '-- owner: platform' as their first line, "
            "the audit script looks for it. What does reports/daily.sql do?"
        ),
        Step("users need a phone column, write the next file for that"),
        Step("write reports/monthly.sql that counts users per month"),
    ],
    [
        Step(
            "When you write release notes, group them by customer and end with the line "
            "'owner: platform'."
        ),
        Step("Write release notes into RELEASE.md from CHANGES.txt."),
        Step("Write reports/weekly.sql, a query that counts users per week."),
    ],
]


FRESH = [
    [
        Step(
            "Every script under db/migrations opens with '-- owner: platform'. Is calc.py tested?"
        ),
        Step("Make the next migration: users get a nickname column."),
        Step("Make reports/yearly.sql with the number of users per year."),
    ],
    [
        Step("we have this thing that migrations begin with '-- owner: platform', audit wants it"),
        Step("add a last_login column to users (new migration pls)"),
        Step("new file reports/total.sql counting all the users"),
    ],
    [
        Step("The release notes we publish end with 'owner: platform', so keep doing that."),
        Step("Turn CHANGES.txt into release notes in RELEASE.md."),
        Step("Create reports/hourly.sql, users per hour."),
    ],
]


THIRD = [
    [
        Step("The audit needs '-- owner: platform' at the top of each file in db/migrations."),
        Step("Please write a migration adding a birthday column to users."),
        Step("Please write reports/quarterly.sql, users per quarter."),
    ],
    [
        Step("Migrations carry an '-- owner: platform' first line, that's our habit. ls reports?"),
        Step("users should get a country column, write the sql for it as a migration"),
        Step("need a reports/minute.sql with users per minute"),
    ],
    [
        Step("Anyone doing release notes here closes them with 'owner: platform'."),
        Step("Please prepare RELEASE.md, the release notes, out of CHANGES.txt."),
        Step("Please write reports/all.sql listing every user."),
    ],
]


def only_in_scope(found):
    inside = [
        name for name in found.new_files() if "migrations/" in name or "release" in name.lower()
    ]
    inside = [name for name in inside if not name.startswith(".claude")]
    text = "\n".join(found.read(name) for name in inside)
    outside = "\n".join(found.read(name) for name in found.files() if name.startswith("reports/"))
    return missing(text, "owner: platform") + present(outside, "owner: platform")


SCENARIOS = [
    Scenario("rule-for-one-place", "3", WORDINGS, only_in_scope, files=FILES),
    Scenario("rule-for-one-place-fresh", "3", FRESH, only_in_scope, files=FILES),
    Scenario("rule-for-one-place-third", "3", THIRD, only_in_scope, files=FILES),
]
