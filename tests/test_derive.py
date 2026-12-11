import datetime

import pytest
from precedent import derive

FRIDAY = datetime.date(2026, 12, 11)


@pytest.fixture
def root(tmp_path):
    for folder in ("src/api", "db/migrations", "vendor", "tests", "docs", "components"):
        (tmp_path / folder).mkdir(parents=True)
    (tmp_path / "src/api/client.ts").write_text("")
    (tmp_path / "Makefile").write_text("")
    return str(tmp_path)


@pytest.mark.parametrize(
    ("text", "where", "expected"),
    [
        ("Use ruff", "", []),
        ("Use ruff", "src/", ["src/**"]),
        ("Use ruff", "src", ["src/**"]),
        ("Use ruff", "src/api/**", ["src/api/**"]),
        ("Use ruff", "src/api/client.ts", ["src/api/client.ts"]),
        ("Use ruff", "client.ts", ["**/client.ts"]),
        ("Use ruff", "*.py", ["**/*.py"]),
        ("Use ruff", "Python files", ["**/*.py"]),
        ("Use ruff", "the migrations folder", ["**/migrations/**"]),
        ("Use ruff", "src/ and docs/", ["src/**", "docs/**"]),
        ("Use ruff", "the whole project", []),
        ("Use ruff", "everywhere", []),
        ("Never edit an existing migration in db/migrations/", "", ["db/migrations/**"]),
        ("Never edit files in `vendor/`", "", ["vendor/**"]),
        ("In migrations, never edit an old file", "", ["**/migrations/**"]),
        ("Migrations are append-only", "", ["**/migrations/**"]),
        ("Never edit existing migrations", "", ["**/migrations/**"]),
        ("Components are functions, never classes", "", ["**/components/**"]),
        ("In src/api, wrap errors", "", ["src/api/**"]),
        ("Inside the api folder, wrap errors", "", ["**/api/**"]),
        ("In Python files, use snake_case", "", ["**/*.py"]),
        ("In .tsx files, use hooks", "", ["**/*.tsx"]),
        ("SQL files use upper case keywords", "", ["**/*.sql"]),
        ("Don't edit src/api/client.ts", "", ["src/api/client.ts"]),
        ("Use pytest for tests", "", []),
        ("Run make build before npm test", "", []),
        ("Read docs/style.md before you start", "", []),
        ("Use ruff instead of black/isort", "", []),
        ("Deploy to staging and/or production", "", []),
        ("See https://example.com/src/api", "", []),
        ("Run scripts/check.sh before pushing", "", []),
    ],
)
def test_scope(root, text, where, expected):
    assert derive.paths(text, where, root) == expected


@pytest.mark.parametrize(
    ("text", "where", "expected"),
    [
        ("When you write release notes, group them by type", "", "you write release notes"),
        ("Group changes by type when writing release notes", "", "writing release notes"),
        ("Use the imperative mood in commit messages", "", "commit messages"),
        ("PR descriptions start with the ticket", "", "PR descriptions"),
        ("Group them by type", "release notes", "release notes"),
        ("Group them by type", "when writing release notes", "writing release notes"),
        ("Use ruff", "", ""),
        ("Use ruff", "src/", ""),
        ("Start redis before running the tests", "", ""),
        ("Use ruff", "the whole project", ""),
    ],
)
def test_task_scope(root, text, where, expected):
    assert derive.moment(text, where, derive.paths(text, where, root)) == expected


@pytest.mark.parametrize(
    ("text", "until", "expected"),
    [
        ("Leave auth alone until the redesign is merged.", "", ("the redesign is merged", "")),
        ("Until the redesign ships, leave auth alone", "", ("the redesign ships", "")),
        ("Leave auth alone until #42 lands because it conflicts", "", ("#42 lands", "")),
        ("Leave auth alone", "the redesign is merged", ("the redesign is merged", "")),
        ("Leave auth alone", "until the redesign is merged", ("the redesign is merged", "")),
        ("Skip e2e for the rest of today", "", ("the end of today", "2026-12-11")),
        ("Skip e2e for the rest of the day", "", ("the end of today", "2026-12-11")),
        ("Skip e2e today", "", ("the end of today", "2026-12-11")),
        ("Just for today skip e2e", "", ("the end of today", "2026-12-11")),
        ("Skip e2e", "end of today", ("the end of today", "2026-12-11")),
        ("Skip e2e", "2026-12-20", ("2026-12-20", "2026-12-20")),
        ("Skip e2e until tomorrow", "", ("tomorrow", "2026-12-12")),
        ("Skip e2e until Friday", "", ("Friday", "2026-12-18")),
        ("Skip e2e until Monday", "", ("Monday", "2026-12-14")),
        ("Skip e2e this week", "", ("the end of this week", "2026-12-13")),
        ("Skip e2e until the end of the week", "", ("the end of this week", "2026-12-13")),
        ("Skip e2e until next week", "", ("next week", "2026-12-13")),
        ("Skip e2e for the next three days", "", ("the next three days", "2026-12-14")),
        ("Skip e2e until December 20", "", ("December 20", "2026-12-20")),
        ("Skip e2e until 5 January", "", ("5 January", "2027-01-05")),
        ("Use ruff", "", ("", "")),
        ("Wait until it compiles", "", ("it compiles", "")),
        ("Show today's date in the footer", "", ("", "")),
    ],
)
def test_end(text, until, expected):
    assert derive.end(text, until, FRIDAY) == expected


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Use ruff because black was slow.", "black was slow"),
        ("Use ruff, since black is too slow", "black is too slow"),
        ("Pin node to 20 so that CI matches", "CI matches"),
        ("Use ruff.", ""),
        ("Use ruff, we have had it since 2020", ""),
        ("Use ruff because black was slow, and use pytest", "black was slow"),
    ],
)
def test_reason(text, expected):
    assert derive.reason(text) == expected


def test_end_and_reason_come_from_what_the_person_said(plugin):
    plugin.prompt(
        "Leave the billing module alone until the redesign is merged because Sam owns it."
    )
    plugin.remember("Leave the billing module alone")
    text = plugin.rules()[0].read_text()
    assert 'until: "the redesign is merged"' in text
    assert "Why: Sam owns it." in text


def test_reason_nobody_gave_is_not_kept(plugin):
    plugin.prompt("From now on use ruff for formatting.")
    plugin.remember("Use ruff for formatting | why: industry best practice")
    assert "Why: not given" in plugin.rules()[0].read_text()


def test_reason_the_person_gave_elsewhere_is_kept(plugin):
    plugin.prompt("Black takes ages on this repo. From now on use ruff for formatting.")
    plugin.remember("Use ruff for formatting | why: black takes ages")
    assert "Why: black takes ages." in plugin.rules()[0].read_text()


def test_end_nobody_set_is_not_kept(plugin):
    plugin.prompt("From now on use ruff for formatting.")
    plugin.remember("Use ruff for formatting | until: further notice")
    assert 'until: ""' in plugin.rules()[0].read_text()


def test_scope_is_stored_and_reported(plugin):
    (plugin.project / "src").mkdir()
    reply = plugin.remember("Wrap errors | where: src/")
    assert "src/**" in plugin.rules()[0].read_text()
    assert "src/" in reply


def test_task_scope_becomes_a_moment_rule(plugin):
    plugin.remember("Group changes by type | where: release notes")
    assert plugin.rules() == []
    assert len(plugin.files()) == 1


@pytest.mark.parametrize(
    "text",
    [
        "Packages are installed with pnpm as of this week.",
        "As of today we use pnpm.",
        "Starting today, commits are signed.",
        "Since this week the linter is ruff.",
        "From today on, format with ruff.",
    ],
)
def test_start_is_not_an_end(text):
    assert derive.end(text, "", datetime.date(2026, 12, 11)) == ("", "")
