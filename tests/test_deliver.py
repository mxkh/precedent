import pytest


@pytest.fixture
def scoped(plugin):
    (plugin.project / "db/migrations").mkdir(parents=True)
    (plugin.project / "src").mkdir()
    plugin.remember("Start each file with an owner line | where: db/migrations/ | why: audits")
    plugin.session = "two"
    plugin.start(session="two")
    return plugin


def write(plugin, name):
    return plugin.before("Write", file_path=str(plugin.project / name), content="x")


@pytest.mark.parametrize(
    "text",
    [
        "Add an email column in db/migrations/002.sql",
        "Write a new migration for emails",
        "look at the migrations folder and add one",
    ],
)
def test_prompt_naming_the_scope_gets_the_rule(scoped, text):
    note = scoped.prompt(text)
    assert "owner line" in note
    assert "audits" in note


@pytest.mark.parametrize("text", ["Fix the login page", "Add src/app.ts", "Write a query"])
def test_other_prompts_do_not(scoped, text):
    assert "owner line" not in scoped.prompt(text)
    assert write(scoped, "src/app.ts") == ""


def test_rule_is_given_once(scoped):
    scoped.prompt("Write a new migration")
    assert scoped.prompt("Write another migration") == ""


def test_unseen_rule_stops_the_first_write_once(scoped):
    scoped.prompt("Add the email column")
    reason = write(scoped, "db/migrations/002.sql")
    assert "owner line" in reason
    assert len(reason) <= 600
    assert write(scoped, "db/migrations/002.sql") == ""


def test_shell_write_is_stopped_too(scoped):
    assert "owner line" in scoped.before("Bash", command="echo x > db/migrations/002.sql")


def test_rule_in_the_prompt_lets_the_write_through(scoped):
    scoped.prompt("Write a new migration")
    assert write(scoped, "db/migrations/002.sql") == ""


def test_reading_a_file_in_scope_counts_as_seen(scoped):
    scoped.after("Read", file_path=str(scoped.project / "db/migrations/001.sql"))
    assert write(scoped, "db/migrations/002.sql") == ""


def test_compaction_forgets_what_was_seen(scoped):
    scoped.prompt("Write a new migration")
    scoped.start(source="compact")
    assert "owner line" in write(scoped, "db/migrations/002.sql")


def test_rule_said_in_this_session_is_not_repeated(plugin):
    (plugin.project / "db").mkdir()
    plugin.remember("Start each file with an owner line | where: db/")
    assert write(plugin, "db/x.sql") == ""


def test_project_wide_rule_is_not_repeated(plugin):
    plugin.remember("Use ruff for formatting")
    plugin.start(session="two")
    plugin.prompt("Hello")
    assert plugin.prompt("Format it with ruff") == ""


@pytest.mark.parametrize(
    ("text", "given"),
    [
        ("Write release notes for 1.2", True),
        ("prepare the release", True),
        ("Take note of this function", False),
        ("Write a test", False),
    ],
)
def test_moment_rule(plugin, text, given):
    plugin.remember("Group changes by customer | where: when writing release notes")
    plugin.start(session="two")
    plugin.prompt("Hello")
    assert ("Group changes" in plugin.prompt(text)) is given


def test_commit_rule_reaches_claude_at_the_commit(plugin):
    plugin.remember("Commit messages start with the ticket number")
    plugin.start(session="two")
    assert "ticket number" in plugin.before("Bash", command="git add -A && git commit -m x")
    assert plugin.before("Bash", command="git commit -m x") == ""


def test_language_rule(plugin):
    plugin.remember("Use single quotes | where: *.py")
    plugin.start(session="two")
    assert "single quotes" in plugin.prompt("Add a script tool.py")


NAMES = (
    "account billing cache driver engine format guard helper index journal kernel layout".split()
)


def test_many_rules_stay_within_the_budget(plugin):
    (plugin.project / "db").mkdir()
    for number in range(12):
        name = NAMES[number]
        plugin.remember(f"Call {name} {f'the {name} of the {name} ' * 8} | where: db/")
    plugin.start(session="two")
    note = plugin.prompt("Change db/x.sql")
    assert len(note) <= 1200
    assert "more" in note
    reason = write(plugin, "db/y.sql")
    assert len(reason) <= 600


def test_write_outside_the_project_is_ignored(scoped, tmp_path):
    assert write(scoped, str(tmp_path / "db/migrations/x.sql")) == ""
