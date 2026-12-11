import pytest
import values

SECRET = values.shapes(values.generator())["github"]


def run(plugin, *steps):
    plugin.prompt("Run the checks")
    for command, ok in steps:
        if command == "EDIT":
            path = str(plugin.project / "a.py")
            plugin.after("Edit", file_path=path, old_string="a", new_string="b")
        elif ok is True:
            plugin.after("Bash", command=command)
        else:
            plugin.failed(command, ok or "Exit code 1\nboom")
    return plugin.stop()


CHANGED = [
    ("./check.sh", "APP_ENV=test ./check.sh"),
    ("pytest", "pytest ."),
    ("./lint.sh", "./lint.sh ."),
    ("npm test", "pnpm test"),
    ("python -m pytest", "uv run pytest"),
    ("python manage.py test", "python3 manage.py test"),
    ("make test", "make -C api test"),
    ("make test", "cd api && make test"),
    ("npm run build", "NODE_OPTIONS=--max-old-space-size=4096 npm run build"),
    ("npm run build 2>&1 | tail -5", "export CI=1; npm run build 2>&1 | tail -5"),
    ("docker compose up -d", "docker compose --profile dev up -d"),
]


@pytest.mark.parametrize(("failed", "worked"), CHANGED)
def test_changed_command_is_a_lesson(plugin, failed, worked):
    question = run(plugin, (failed, False), (worked, True))
    assert "precedent:remember" in question
    assert "failed" in question
    assert "nothing to confirm" in question
    assert len(question) <= 600


def test_the_working_form_is_shown_exactly(plugin):
    question = run(plugin, ("pytest", False), ("ENV=x pytest -q .", True))
    assert "`ENV=x pytest -q .`" in question
    assert "`pytest`" in question


@pytest.mark.parametrize(
    "steps",
    [
        [
            ("python report.py", False),
            ("ls -la tools build 2>&1; cat report.py 2>&1; cat a 2>/dev/null", True),
            ("cat report.py; python prepare.py && python report.py", True),
        ],
        [("python report.py", False), ("python prepare.py", True), ("python report.py", True)],
        [("python report.py", False), ("python prepare.py && python report.py", True)],
        [("make test", False), ("ls", True), ("docker compose up -d", True), ("make test", True)],
    ],
)
def test_missing_step_is_a_lesson(plugin, steps):
    question = run(plugin, *steps)
    assert "after" in question
    assert "precedent:remember" in question


@pytest.mark.parametrize(
    "steps",
    [
        [("pytest", False), ("EDIT", True), ("pytest", True)],
        [("pytest", False), ("EDIT", True), ("pytest .", True)],
        [("pytest", False), ("sed -i s/a/b/ a.py", True), ("pytest", True)],
        [("grep -r x .", False), ("grep -ri x .", True)],
        [("diff a b", False), ("diff a a", True)],
        [("ls nope", False), ("ls", True)],
        [("cat a", False), ("cat b", True)],
        [("pytest tests/a.py", False), ("pytest tests/b.py", True)],
        [("make test", False), ("pytest", True)],
        [("pytest", False), ("ls", True), ("pytest", True)],
        [("pytest", False), ("pytest", True)],
        [("pytest", True), ("pytest .", True)],
        [("pytest", "Command timed out after 2m"), ("pytest .", True)],
        [("pytest", "Exit code 130\n"), ("pytest .", True)],
        [("git push", False), ("git status", True)],
        [("npm test", False)],
    ],
)
def test_other_outcomes_are_not(plugin, steps):
    assert run(plugin, *steps) == ""


def test_exit_code_printed_by_the_command_counts(plugin):
    plugin.prompt("Run the checks")
    fields = {"tool_name": "Bash", "tool_input": {"command": './check.sh; echo "exit: $?"'}}
    plugin.send("PostToolUse", **fields, tool_response={"stdout": "boom\nexit: 1\n"})
    plugin.after("Bash", command="APP_ENV=test ./check.sh")
    assert "APP_ENV=test" in plugin.stop()


def test_command_with_a_secret_gives_no_lesson(plugin):
    assert run(plugin, ("./check.sh", False), (f"TOKEN={SECRET} ./check.sh", True)) == ""
    text = "".join(path.read_text() for path in plugin.scratch())
    assert SECRET not in text


def test_lesson_that_was_kept_is_not_asked_about(plugin):
    plugin.prompt("Run the checks")
    plugin.failed("./check.sh")
    plugin.after("Bash", command="APP_ENV=test ./check.sh")
    plugin.remember(
        "Run `APP_ENV=test ./check.sh`, not `./check.sh` | why: it needs an environment"
    )
    assert plugin.stop() == ""
    (path,) = plugin.rules()
    assert "it needs an environment" in path.read_text()


def test_keeping_a_lesson_does_not_ban_the_working_form(plugin):
    plugin.remember("Run `APP_ENV=test ./check.sh`, not `./check.sh`")
    plugin.remember("Run `pytest .`, not `pytest` alone")
    plugin.remember("Use `pnpm test`, not `npm test`")
    for command in ("APP_ENV=test ./check.sh", "pytest .", "pnpm test", "npm install"):
        assert plugin.before("Bash", command=command) == ""


def test_reason_of_a_lesson_is_kept_though_the_person_never_said_it(plugin):
    plugin.prompt("Run ./check.sh please")
    plugin.remember("Run ./check.sh with APP_ENV=test | why: it exits early otherwise")
    assert "it exits early otherwise" in plugin.rules()[0].read_text()


def test_lesson_is_asked_about_once(plugin):
    assert run(plugin, ("pytest", False), ("pytest .", True))
    assert plugin.stop() == ""
    plugin.prompt("Thanks")
    assert plugin.stop() == ""
