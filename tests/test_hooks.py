import json
import os
import shlex
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SETTINGS = json.loads((ROOT / ".claude/settings.json").read_text())


def hook_commands(event, tool=None):
    return [
        hook["command"]
        for group in SETTINGS["hooks"][event]
        if tool is None or tool in group["matcher"].split("|")
        for hook in group["hooks"]
    ]


def run(command, payload):
    text = payload if isinstance(payload, str) else json.dumps(payload)
    return subprocess.run(
        ["/bin/sh", "-c", command],
        input=text,
        capture_output=True,
        text=True,
        env={**os.environ, "CLAUDE_PROJECT_DIR": str(ROOT)},
        cwd="/",
        check=False,
    )


def decisions(tool, **tool_input):
    payload = {"tool_name": tool, "tool_input": tool_input, "cwd": str(ROOT)}
    results = [run(command, payload) for command in hook_commands("PreToolUse", tool)]
    assert results
    assert all(result.returncode == 0 and result.stderr == "" for result in results)
    outputs = [
        json.loads(result.stdout)["hookSpecificOutput"] for result in results if result.stdout
    ]
    assert all(output["hookEventName"] == "PreToolUse" for output in outputs)
    return [
        (output["permissionDecision"], output["permissionDecisionReason"]) for output in outputs
    ]


def test_existing_permissions_are_kept():
    assert SETTINGS["permissions"]["allow"] == [
        "Write(/.worklog/**)",
        "Edit(/.worklog/**)",
        "Bash(date -u:*)",
    ]


def test_every_hook_runs_an_executable_thin_wrapper():
    commands = hook_commands("UserPromptSubmit") + hook_commands("PreToolUse")
    for command in commands:
        script = Path(shlex.split(command)[0].replace("$CLAUDE_PROJECT_DIR", str(ROOT)))
        assert script.parent == ROOT / "tools/guards"
        assert os.access(script, os.X_OK)
        assert len(script.read_text().splitlines()) <= 3


def test_prompt_hook_blocks_cyrillic():
    (command,) = hook_commands("UserPromptSubmit")
    result = run(command, {"prompt": "\u0442\u0430\u043a"})
    output = json.loads(result.stdout)
    assert result.returncode == 0
    assert output["decision"] == "block"
    assert "English" in output["reason"]


def test_prompt_hook_allows_english():
    (command,) = hook_commands("UserPromptSubmit")
    result = run(command, {"prompt": "yes"})
    assert (result.returncode, result.stdout, result.stderr) == (0, "", "")


@pytest.mark.parametrize(
    ("tool", "tool_input"),
    [
        ("Bash", {"command": "git rebase main"}),
        ("Bash", {"command": "rm -rf .worklog"}),
        ("Write", {"file_path": str(ROOT / "CLAUDE.md"), "content": "x"}),
        (
            "Edit",
            {"file_path": str(ROOT / ".worklog/README.md"), "old_string": "a", "new_string": "b"},
        ),
    ],
)
def test_tool_hook_denies(tool, tool_input):
    ((decision, message),) = decisions(tool, **tool_input)
    assert decision == "deny"
    assert message.startswith("Rule: ")
    assert "Why: " in message


@pytest.mark.parametrize(
    ("tool", "tool_input"),
    [
        ("Bash", {"command": "git status && ls .worklog"}),
        ("Write", {"file_path": str(ROOT / ".worklog/2099-01-01T000000Z-x.md"), "content": "x"}),
        ("Edit", {"file_path": str(ROOT / "Makefile"), "old_string": "a", "new_string": "b"}),
    ],
)
def test_tool_hook_allows(tool, tool_input):
    assert decisions(tool, **tool_input) == []


@pytest.mark.parametrize("event", ["UserPromptSubmit", "PreToolUse"])
def test_unreadable_input_is_refused(event):
    for command in hook_commands(event):
        result = run(command, "not json")
        assert result.returncode == 2
        assert "could not read" in result.stderr
