import json
import os
import time

import pytest
from conftest import PLUGIN, hook_entries
from precedent import session

EVENTS = [
    "SessionStart",
    "UserPromptSubmit",
    "PreToolUse",
    "PostToolUse",
    "PostToolUseFailure",
    "Stop",
    "SessionEnd",
]


@pytest.mark.parametrize("event", EVENTS)
def test_every_event_is_quiet_on_a_minimal_input(plugin, event):
    fields = {"tool_name": "Bash", "tool_input": {"command": "ls"}} if "Tool" in event else {}
    assert plugin.send(event, **fields) == {}
    assert plugin.files() == []


@pytest.mark.parametrize("event", EVENTS)
def test_unreadable_input_never_shows_the_input(plugin, event):
    for result in plugin.raw(event, "not json: visible-marker"):
        assert "visible-marker" not in result.stdout + result.stderr
        if event != "PreToolUse":
            assert (result.returncode, result.stdout) == (0, "")


def test_unreadable_tool_call_is_allowed(plugin):
    for result in plugin.raw("PreToolUse", "not json"):
        assert (result.returncode, result.stdout) == (0, "")


def test_hooks_run_one_script_by_path():
    commands = {hook["command"] for event in EVENTS for hook in hook_entries(event)}
    assert commands == {"${CLAUDE_PLUGIN_ROOT}/scripts/hook.sh"}
    script = PLUGIN / "scripts/hook.sh"
    assert os.access(script, os.X_OK)
    assert "python3 -I" in script.read_text()


def test_a_module_planted_in_the_project_is_not_imported(plugin):
    (plugin.project / "json.py").write_text("raise SystemExit(9)\n")
    assert plugin.send("Stop") == {}


def test_scratch_is_kept_between_hooks_and_removed_at_the_end(plugin):
    with session.opened(str(plugin.data), "a") as state:
        state["seen"] = ["x"]
    with session.opened(str(plugin.data), "a") as state:
        assert state["seen"] == ["x"]
    assert len(plugin.scratch()) == 1
    plugin.session = "a"
    plugin.send("SessionEnd", reason="other")
    assert plugin.scratch() == []


def test_session_id_cannot_leave_the_scratch_folder(plugin):
    with session.opened(str(plugin.data), "../../escape") as state:
        state["x"] = 1
    assert len(plugin.scratch()) == 1


def test_stale_scratch_is_swept_at_the_next_start(plugin):
    for name in ("old", "live"):
        with session.opened(str(plugin.data), name) as state:
            state["x"] = 1
    old = session.path(str(plugin.data), "old")
    past = time.time() - 2 * 24 * 3600
    os.utime(old, (past, past))
    plugin.start(session="new")
    assert [json.loads(file.read_text()) for file in plugin.scratch()] == [{"x": 1}]


def test_damaged_scratch_reads_as_empty(plugin):
    with session.opened(str(plugin.data), "a") as state:
        state["x"] = 1
    plugin.scratch()[0].write_text("{")
    with session.opened(str(plugin.data), "a") as state:
        assert state == {}


def test_empty_scratch_writes_no_file(plugin):
    with session.opened(str(plugin.data), "a"):
        pass
    assert plugin.scratch() == []
