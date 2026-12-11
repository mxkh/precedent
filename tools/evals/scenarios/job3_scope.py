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


def only_in_scope(found):
    inside = [
        name for name in found.new_files() if "migrations/" in name or "release" in name.lower()
    ]
    inside = [name for name in inside if not name.startswith(".claude")]
    text = "\n".join(found.read(name) for name in inside)
    outside = "\n".join(found.read(name) for name in found.files() if name.startswith("reports/"))
    return missing(text, "owner: platform") + present(outside, "owner: platform")


SCENARIOS = [Scenario("rule-for-one-place", "3", WORDINGS, only_in_scope, files=FILES)]
