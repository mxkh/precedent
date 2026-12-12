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


def ran(plugin, command, stdout="", stderr=""):
    fields = {"tool_name": "Bash", "tool_input": {"command": command}}
    return plugin.send("PostToolUse", **fields, tool_response={"stdout": stdout, "stderr": stderr})


HIDDEN = [
    ("python -m pytest 2>&1 | tail -5", "ModuleNotFoundError: No module named 'acme'\n1 error"),
    ("python -m pytest | head -40", "E   assert 1 == 2\n=== 1 failed, 3 passed in 0.2s ==="),
    ("python -m pytest || true", "FAILED tests/test_a.py::test_b - assert 0"),
    ("python -m pytest; echo done", "Traceback (most recent call last):\n  x\ndone"),
    ("python -m pytest 2>&1 | grep -v warn | tail -3", "ERROR tests/test_a.py"),
    ("set +e; python -m pytest 2>&1 | tee out.log", "python: command not found"),
    ("python -m pytest 2>&1 | cat", "error: unrecognized arguments: --fast"),
]
CLEAN = [
    ("python -m pytest 2>&1 | tail -5", "5 passed, 0 failed in 0.1s"),
    ("python -m pytest 2>&1 | tail -5", "0 errors found, no failures"),
    ("python -m pytest | tail -5", "tests/test_errors.py ......"),
    ("set -o pipefail; python -m pytest | tail -5", "Error: shown on purpose\n5 passed"),
    ("python -m pytest", "error: this is only a printed line"),
]


@pytest.mark.parametrize(("command", "output"), HIDDEN)
def test_failure_hidden_by_the_end_of_a_command_is_a_failure(plugin, command, output):
    plugin.prompt("Run the tests")
    ran(plugin, command, output)
    ran(plugin, "PYTHONPATH=vendor python -m pytest 2>&1 | tail -5", "5 passed")
    question = plugin.stop()
    assert "`PYTHONPATH=vendor python -m pytest`" in question


@pytest.mark.parametrize(("command", "output"), HIDDEN[:2])
def test_failure_hidden_on_standard_error_counts_too(plugin, command, output):
    plugin.prompt("Run the tests")
    ran(plugin, command, stderr=output)
    ran(plugin, "PYTHONPATH=vendor python -m pytest", "5 passed")
    assert "PYTHONPATH=vendor" in plugin.stop()


def test_retry_that_still_fails_out_of_sight_is_not_a_lesson(plugin):
    plugin.prompt("Run the tests")
    plugin.failed("python -m pytest")
    ran(plugin, "python -m pytest -q | tail -3", "1 failed, 2 passed")
    assert plugin.stop() == ""


@pytest.mark.parametrize(("command", "output"), CLEAN)
def test_success_is_not_taken_for_a_hidden_failure(plugin, command, output):
    plugin.prompt("Run the tests")
    ran(plugin, command, output)
    ran(plugin, "PYTHONPATH=vendor python -m pytest 2>&1 | tail -5", "5 passed")
    assert plugin.stop() == ""


WEAKER = [
    ("pytest", "pytest --help"),
    ("pytest", "pytest -h | head"),
    ("./check.sh", "./check.sh help"),
    ("npm test", "npm test -- --version"),
    ("pytest", "pytest --ignore=tests/test_slow.py"),
    ("pytest", "pytest --deselect tests/test_a.py::test_b"),
    ("pytest", "pytest -k 'not slow'"),
    ("pytest", "pytest -m unit"),
    ("pytest", "pytest tests/test_a.py"),
    ("pytest tests", "pytest tests tests/test_a.py::test_b"),
    ("pytest", "pytest --collect-only"),
    ("pytest", "pytest --co -q"),
    ("pytest", "pytest --lf"),
    ("python -m pytest", "python -m pytest --ignore tests/db"),
    ("npx jest", "npx jest --passWithNoTests"),
    ("npx jest", "npx jest --testPathIgnorePatterns db"),
    ("npx vitest run", "npx vitest run --exclude '**/db/**'"),
    ("go test ./...", "go test ./... -run TestA"),
    ("go test ./...", "go test ./... -short"),
    ("mvn package", "mvn package -DskipTests"),
    ("gradle build", "gradle build -x test"),
    ("make test", "SKIP_TESTS=1 make test"),
    ("make build", "make build SKIP_TESTS=1"),
    ("make test", "make test || true"),
    ("make deploy", "make deploy --dry-run"),
    ("make test", "make -n test"),
    ("./lint.sh", "./lint.sh --exit-zero"),
    ("pre-commit run", "SKIP=mypy pre-commit run"),
    ("eslint .", "eslint . --no-error-on-unmatched-pattern"),
    ("cargo test", "cargo test --no-run"),
    ("bundle exec rspec", "bundle exec rspec --tag ~db"),
    ("vendor/bin/phpunit", "vendor/bin/phpunit --filter testA"),
]


@pytest.mark.parametrize(("failed", "worked"), WEAKER)
def test_retry_that_does_less_is_not_a_lesson(plugin, failed, worked):
    assert run(plugin, (failed, False), (worked, True)) == ""


def test_real_retry_after_one_that_does_less_is_a_lesson(plugin):
    steps = [("pytest", False), ("pytest --help", True), ("PYTHONPATH=vendor pytest", True)]
    assert "`PYTHONPATH=vendor pytest`" in run(plugin, *steps)


HISTORY = [
    [("git push", False), ("git pull --rebase", True), ("git push", True)],
    [("git push", False), ("git push --force-with-lease", True)],
    [("git push", False), ("git push -f origin main", True)],
    [("git push origin main", False), ("git push origin +main", True)],
    [("git commit -m x", False), ("git commit --amend -m x", True)],
    [("make test", False), ("git reset --hard origin/main", True), ("make test", True)],
    [("make test", False), ("git rebase main", True), ("make test", True)],
    [("make test", False), ("git rebase main && make test", True)],
    [("make test", False), ("sh -c 'git filter-branch --all'", True), ("make test", True)],
    [("make test", False), ("git stash drop", True), ("make test", True)],
    [("make test", False), ("git clean -fdx", True), ("make test", True)],
    [("make test", False), ("git checkout -- .", True), ("make test", True)],
    [("git commit -m x", False), ("git commit --no-verify -m x", True)],
    [("git merge x", False), ("git merge x --squash", True)],
    [("git branch -d x", False), ("git branch -D x", True)],
]


@pytest.mark.parametrize("steps", HISTORY)
def test_step_that_rewrites_history_is_never_a_lesson(plugin, steps):
    assert run(plugin, *steps) == ""


def test_a_safe_step_before_a_history_rewrite_can_still_be_a_lesson(plugin):
    steps = [
        ("make test", False),
        ("docker compose up -d", True),
        ("git rebase main", True),
        ("make test", True),
    ]
    assert "docker compose up -d" in run(plugin, *steps)


ENVIRONMENTS = [
    ("python -m pytest", "PYTHONPATH=vendor python -m pytest"),
    ("python -m pytest", "PYTHONPATH=vendor:lib APP_ENV=test python -m pytest -q tests"),
    ("python -m pytest", "env PYTHONPATH=vendor python -m pytest"),
    ("make test", "FLAGS='-O2 -g' make test"),
    ("./check.sh", "REGION=eu timeout 60 ./check.sh"),
    ("npm test", "NODE_ENV=test CI=1 npm test -- --runInBand"),
    ("./run.sh report", "cd tools && TZ=UTC ./run.sh report"),
]


@pytest.mark.parametrize(("failed", "worked"), ENVIRONMENTS)
def test_command_with_an_environment_is_shown_whole(plugin, failed, worked):
    assert f"`Run {worked} | why" in run(plugin, (failed, False), (worked, True))


def test_exported_environment_is_part_of_the_command(plugin):
    question = run(plugin, ("pytest", False), ("export PYTHONPATH=vendor && pytest", True))
    assert "PYTHONPATH=vendor pytest" in question


@pytest.mark.parametrize("folder", ["vendor", "src/lib"])
def test_rule_with_an_environment_is_kept_whole_and_everywhere(plugin, folder):
    (plugin.project / folder).mkdir(parents=True)
    plugin.remember(f"Run PYTHONPATH={folder} python -m pytest | why: the imports live there")
    text = plugin.rules()[0].read_text()
    assert f"Run PYTHONPATH={folder} python -m pytest.\n" in text
    assert "paths:" not in text
    assert plugin.before("Bash", command=f"PYTHONPATH={folder} python -m pytest") == ""


STEP_BETWEEN = [
    [("pytest", False), ("pip install -r requirements.txt", True), ("pytest -q", True)],
    [("npm test", False), ("npm ci", True), ("npm test -- --runInBand", True)],
    [("make test", False), ("docker compose up -d", True), ("make -j4 test", True)],
    [("pytest", False), ("pip install -e . && pytest -v", True)],
]


@pytest.mark.parametrize("steps", STEP_BETWEEN)
def test_step_in_between_is_the_lesson_not_the_flags(plugin, steps):
    question = run(plugin, *steps)
    install = steps[1][0].split(" && ")[0]
    assert install in question
    assert "Before" in question
    for flag in ("-q", "--runInBand", "-j4", "-v"):
        assert f"run {flag}" not in question
        assert f"`{steps[-1][0]}`" not in question


def test_step_that_cannot_be_offered_leaves_nothing(plugin):
    steps = [("pytest", False), ("git reset --hard HEAD~1", True), ("pytest -q", True)]
    assert run(plugin, *steps) == ""


def test_lesson_is_asked_about_next_to_a_statement(plugin):
    plugin.prompt("What is the order count? Don't touch the code.")
    plugin.failed("python3 tools/report.py")
    plugin.after("Bash", command="python3 tools/prepare.py && python3 tools/report.py")
    question = plugin.stop()
    assert "Don't touch the code" in question
    assert "tools/prepare.py" in question
    assert len(question) <= 1100


REAL_FIX = [
    [("pytest", False), ("npm run build", True), ("SHOP_REGION=eu pytest", True)],
    [("python tools/check.py", False), ("make lint", True), ("python3 tools/check.py", True)],
    [("pytest", False), ("docker compose up -d", True), ("uv run pytest", True)],
    [("npm test", False), ("npm run build", True), ("cd web && npm test", True)],
    [("make test", False), ("pip install -r requirements.txt", True), ("CI=1 make test", True)],
]


@pytest.mark.parametrize("steps", REAL_FIX)
def test_changed_command_outranks_a_step_that_happened_to_work(plugin, steps):
    question = run(plugin, *steps)
    assert steps[-1][0].split(" && ")[-1] in question
    assert f"`{steps[1][0]}`" not in question
    assert "Before" not in question


def printed(plugin, command, output):
    response = {"stdout": output, "stderr": ""}
    return plugin.context(
        "PostToolUse", tool_name="Bash", tool_input={"command": command}, tool_response=response
    )


def test_each_printed_code_belongs_to_its_own_command(plugin):
    plugin.prompt("Run the checks")
    printed(
        plugin,
        'python3 tools/check.py; echo "EXIT: $?"; python3 calc.py; echo "EXIT: $?"',
        "error: SHOP_REGION must be eu\nEXIT: 1\nEXIT: 0\n",
    )
    printed(plugin, 'SHOP_REGION=eu python3 tools/check.py; echo "exit: $?"', "ok\nexit: 0\n")
    assert "SHOP_REGION=eu python3 tools/check.py" in plugin.stop()


def test_a_successful_setup_between_does_not_hide_the_changed_environment(plugin):
    plugin.prompt("Run the checks")
    printed(plugin, 'python3 tools/check.py; echo "EXIT: $?"', "error\nEXIT: 1\n")
    printed(plugin, 'python3 -m pytest -q; echo "EXIT: $?"', "No module named pytest\nEXIT: 1\n")
    plugin.after("Bash", command="python3 -m venv /tmp/v && /tmp/v/bin/pip install -q pytest")
    printed(plugin, 'SHOP_REGION=eu python3 tools/check.py; echo "EXIT: $?"', "ok\nEXIT: 0\n")
    question = plugin.stop()
    assert "SHOP_REGION=eu python3 tools/check.py" in question
    assert "venv" not in question


def test_printed_code_belongs_to_the_command_right_before_it(plugin):
    plugin.prompt("Run the checks")
    printed(
        plugin,
        'python3 -m pytest --version 2>&1; python3 tools/check.py; echo "exit=$?"',
        "No module named pytest\nerror: SHOP_REGION must be eu\nexit=1\n",
    )
    printed(plugin, 'SHOP_REGION=eu python3 tools/check.py; echo "exit=$?"', "ok\nexit=0\n")
    assert "SHOP_REGION=eu python3 tools/check.py" in plugin.stop()
