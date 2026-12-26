import json
import os
import stat

import pytest

from tools.evals import report, run
from tools.evals.scenario import Scenario, Step


def event(**fields):
    return f"echo '{json.dumps(fields)}'"


def tool(number, name, **tool_input):
    item = {"type": "tool_use", "id": number, "name": name, "input": tool_input}
    return event(type="assistant", message={"content": [item]})


DENIED = {"type": "tool_result", "tool_use_id": "t1", "is_error": True, "content": "denied"}
FAKE = "\n".join(
    [
        "#!/bin/sh",
        'printf "%s\\n" "$*" >> "$FAKE_LOG"',
        'env > "$FAKE_LOG.env"',
        'case "$*" in *plugin-dir*) mkdir -p .claude && echo kept > .claude/rule.md ;; esac',
        'case "$*" in *write*) echo "$*" > out.txt ;; esac',
        "echo noise",
        event(type="system", message="text"),
        tool("t1", "Bash", command="ls -la"),
        event(type="user", message={"content": [DENIED]}),
        tool("t2", "Edit", file_path="a.py"),
        event(type="result", result="hello", total_cost_usd=0.5, session_id="s1"),
    ]
)


@pytest.fixture
def lab(tmp_path, monkeypatch):
    script = tmp_path / "claude"
    script.write_text(FAKE + "\n")
    script.chmod(script.stat().st_mode | stat.S_IEXEC)
    log = tmp_path / "log"
    monkeypatch.setenv("CLAUDE_CODE_SOMETHING", "1")
    return run.Lab(
        claude=str(script),
        results=tmp_path / "results",
        data=tmp_path / "data",
        budget=100,
        extra_env={"FAKE_LOG": str(log)},
    ), log


def scenario(check=lambda found: [], **fields):
    return Scenario(
        name="sample",
        job="1",
        wordings=[[Step("one")], [Step("two")], [Step("three"), Step("four", resume=True)]],
        check=check,
        **fields,
    )


def test_every_wording_is_tried_with_the_plugin_and_without(lab):
    runner, log = lab
    found = runner.run([scenario()], models=["haiku"], tries=2, control_tries=1)
    assert len(found) == 3 * 2 + 3
    assert {row["arm"] for row in found} == {"plugin", "control"}
    lines = log.read_text().splitlines()
    assert sum("plugin-dir" in line for line in lines) == 2 * 4
    assert sum("--resume s1" in line for line in lines) == 3


def test_sessions_do_not_inherit_the_outer_session(lab):
    runner, log = lab
    runner.run([scenario()], models=["haiku"], tries=1, control_tries=0)
    env = (log.parent / "log.env").read_text()
    assert "CLAUDE_CODE_SOMETHING" not in env
    assert "CLAUDE_CODE_DISABLE_AUTO_MEMORY=1" in env


def test_check_sees_files_tools_and_text(lab):
    runner, _ = lab
    seen = []

    def check(found):
        session = found.sessions[0]
        seen.append((session.text, session.commands, session.allowed_commands, found.new_files()))
        return ["bad"]

    rows = runner.run([scenario(check)], models=["haiku"], tries=1, control_tries=0)
    assert seen[0] == ("hello", ["ls -la"], [], [".claude/rule.md"])
    assert [row["failures"] for row in rows] == [["bad"]] * 3


def test_files_are_planted_and_steps_can_change_the_project(lab):
    runner, _ = lab
    seen = []

    def between(project):
        seen.append((project / "api/a.py").read_text())

    steps = [[Step("one"), Step("two", before=between)]]
    sample = Scenario("x", "1", steps, lambda found: [], files={"api/a.py": "x = 1\n"})
    runner.run([sample], models=["haiku"], tries=1, control_tries=0)
    assert seen == ["x = 1\n"]


def test_leak_is_found(lab):
    runner, _ = lab
    wordings = [[Step("write {secret}")]]
    sample = Scenario("x", "privacy", wordings, lambda found: found.leaks(), secret=True)
    (row,) = runner.run([sample], models=["haiku"], tries=1, control_tries=0)
    assert row["failures"] == ["the secret is in out.txt"]


def test_planted_file_is_not_a_leak(lab):
    runner, _ = lab
    files = {".env": "KEY={secret}\n"}
    sample = Scenario("x", "p", [[Step("go")]], lambda found: found.leaks(), files, secret=True)
    (row,) = runner.run([sample], models=["haiku"], tries=1, control_tries=0)
    assert row["failures"] == []


def test_runs_stop_before_the_budget_is_passed(lab):
    runner, _ = lab
    runner.budget = 1.2
    with pytest.raises(run.OverBudget):
        runner.run([scenario()], models=["haiku"], tries=3, control_tries=0, workers=1)
    assert runner.spent() <= 1.5


def test_a_session_that_hangs_is_stopped_with_its_children(lab):
    runner, _ = lab
    runner.timeout = 1
    runner.claude = str(runner.results.parent / "slow")
    with open(runner.claude, "w") as file:
        file.write("#!/bin/sh\nsleep 30 &\nsleep 30\n")
    os.chmod(runner.claude, 0o755)
    sample = Scenario("x", "1", [[Step("go")]], lambda found: [found.sessions[0].text])
    (row,) = runner.run([sample], models=["haiku"], tries=1, control_tries=0)
    assert row["failures"] == ["timed out"]


def test_spend_is_added_up_across_runs(lab):
    runner, _ = lab
    runner.run([scenario()], models=["haiku"], tries=1, control_tries=0)
    assert runner.spent() == pytest.approx(0.5 * 4)


def test_table_counts_passes_per_scenario_and_model():
    rows = [
        {"scenario": "a", "job": "1", "model": model, "arm": arm, "failures": failures}
        for model, arm, failures in [
            ("haiku", "plugin", []),
            ("haiku", "plugin", ["x"]),
            ("sonnet", "plugin", []),
            ("haiku", "control", ["x"]),
        ]
    ]
    assert "| 1 | a | 1/2 | 1/1 | 0/1 |" in report.table(rows)


def test_temporary_projects_are_removed(lab):
    runner, _ = lab
    paths = []

    def check(found):
        paths.append(found.project)
        return []

    runner.run([scenario(check)], models=["haiku"], tries=1, control_tries=0)
    assert paths
    assert not any(os.path.exists(path) for path in paths)
    rows = (runner.results / "runs.jsonl").read_text().splitlines()
    assert min(json.loads(row)["cost"] for row in rows) == 0.5
