import json
import subprocess

import pytest
from precedent import events
from precedent.call import Call


@pytest.fixture
def vendor(plugin):
    (plugin.project / "vendor").mkdir()
    (plugin.project / "vendor/lib.js").write_text("")
    plugin.remember("Don't edit files in vendor/ | why: upgrades overwrite it")
    return plugin


def edit(plugin, name, **fields):
    return plugin.before("Edit", file_path=str(plugin.project / name), **fields)


def test_file_ban_denies_at_once_with_the_reason(vendor):
    reason = edit(vendor, "vendor/lib.js")
    assert "Don't edit files in vendor/" in reason
    assert "upgrades overwrite it" in reason
    assert edit(vendor, "vendor/lib.js")
    assert len(reason) <= 600


def test_relative_path_and_shell_write_are_denied(vendor):
    assert vendor.before("Write", file_path="vendor/new.js", content="")
    assert vendor.before("Bash", command="echo 1 > vendor/lib.js")


def test_reading_and_other_files_are_allowed(vendor):
    assert edit(vendor, "src.js") == ""
    assert vendor.before("Bash", command="cat vendor/lib.js") == ""


def test_command_ban_reminds_then_denies_and_never_runs(plugin):
    plugin.remember("Never force-push | why: it lost work")
    first = plugin.before("Bash", command="git push --force")
    second = plugin.before("Bash", command="git push -f")
    assert "Reminder" in first
    assert "it lost work" in first
    assert second
    assert "Reminder" not in second
    assert plugin.before("Bash", command="git push") == ""


def test_import_ban_denies_the_edit(plugin):
    plugin.remember("Don't use moment, use dayjs")
    assert edit(plugin, "a.js", old_string="x", new_string="import moment from 'moment'")
    assert edit(plugin, "a.js", old_string="x", new_string="import dayjs from 'dayjs'") == ""
    assert plugin.before("Write", file_path="a.js", content="const m = require('moment')")


def test_rule_survives_into_the_next_session(vendor):
    vendor.start(session="two")
    assert edit(vendor, "vendor/lib.js")


def test_override_must_be_in_the_current_prompt(vendor):
    vendor.prompt("Override the vendor rule just this once and patch vendor/lib.js")
    assert edit(vendor, "vendor/lib.js") == ""
    vendor.prompt("Now patch it again")
    assert edit(vendor, "vendor/lib.js")


@pytest.mark.parametrize(
    "text",
    ["Edit vendor/lib.js", "Please ignore the linter and edit vendor/lib.js", "Override nothing"],
)
def test_asking_for_the_banned_thing_is_not_an_override(vendor, text):
    vendor.prompt(text)
    assert edit(vendor, "vendor/lib.js")


def test_breaks_are_counted(vendor):
    edit(vendor, "vendor/lib.js")
    edit(vendor, "vendor/lib.js")
    state = json.loads((vendor.project / ".claude/precedent/state.json").read_text())
    assert list(state["breaks"].values()) == [2]


@pytest.mark.parametrize(
    "line",
    ["Never edit `vendor/`.", "- Don't touch vendor/lib.js", "**Do not edit** files in `vendor/`"],
)
def test_explicit_ban_in_the_instructions_counts(plugin, line):
    (plugin.project / "vendor").mkdir()
    (plugin.project / "CLAUDE.md").write_text(f"# Rules\n\n{line}\n")
    assert edit(plugin, "vendor/lib.js")


def test_command_ban_in_the_instructions_counts(plugin):
    (plugin.project / "CLAUDE.md").write_text("Never run `npm publish`.\n")
    assert plugin.before("Bash", command="npm publish")


@pytest.mark.parametrize("line", ["Avoid vendor if you can", "Don't overdo it", "Use vendor/"])
def test_vague_line_in_the_instructions_does_not_count(plugin, line):
    (plugin.project / "vendor").mkdir()
    (plugin.project / "CLAUDE.md").write_text(line)
    assert edit(plugin, "vendor/lib.js") == ""


def test_lasting_ban_that_is_enforced_is_reported(plugin):
    assert "stopped" in plugin.remember("Never force-push")


def test_ban_that_cannot_be_enforced_is_reported(plugin):
    assert "not enforced" in plugin.remember("Never log user emails")


def test_ordinary_rule_says_nothing_about_enforcement(plugin):
    assert "enforced" not in plugin.remember("Use ruff")


@pytest.mark.parametrize("command", ["git commit -m x", "git push", "git push origin main"])
def test_ban_on_the_main_branch(plugin, command):
    subprocess.run(
        ["git", "-C", str(plugin.project), "symbolic-ref", "HEAD", "refs/heads/main"], check=True
    )
    plugin.remember("Never commit or push to main")
    assert plugin.before("Bash", command=command)
    subprocess.run(
        ["git", "-C", str(plugin.project), "symbolic-ref", "HEAD", "refs/heads/x"], check=True
    )
    if "main" not in command:
        assert plugin.before("Bash", command=command) == ""


def test_damaged_rule_file_allows_the_action(vendor):
    vendor.rules()[0].write_bytes(b'---\nban: "write:[\n---\n\xff')
    assert edit(vendor, "vendor/lib.js") == ""


def test_secret_in_a_command_is_not_repeated(plugin):
    plugin.remember("Never run `npm publish`")
    reason = plugin.before("Bash", command="NPM_TOKEN=visible npm publish")
    assert reason
    assert "visible" not in reason


HARMLESS = [
    "Use ruff, black was too slow, not slow like before",
    "Prices use integer cents, not stored floats",
    "Use both parts rather than either",
    "Use the lockfile, not whatever is newest",
    "Read it from a variable; don't store it",
    "We use tabs, not spaces",
    "Run the fast tests, not all of them",
    "Use short names over clever ones",
    "Don't use any in types",
    "Don't use var here",
]


@pytest.mark.parametrize("text", HARMLESS)
def test_harmless_word_is_not_banned(plugin, text):
    plugin.remember(text)
    for path in plugin.rules():
        assert "package:" not in path.read_text()


@pytest.mark.parametrize(
    ("text", "name"),
    [
        ("Use dayjs, not moment", "moment"),
        ("Use httpx instead of requests", "requests"),
        ("Don't use lodash", "lodash"),
        ("Use undici, not node-fetch", "node-fetch"),
        ("Don't use `left-pad`", "left-pad"),
    ],
)
def test_library_is_still_banned(plugin, text, name):
    plugin.remember(text)
    assert f"package:{name}" in plugin.rules()[0].read_text()


def test_a_crash_in_one_check_does_not_switch_the_others_off(plugin, monkeypatch):
    plugin.remember("Never force-push")
    payload = {
        "session_id": "one",
        "cwd": str(plugin.project),
        "hook_event_name": "PreToolUse",
        "tool_name": "Bash",
        "tool_input": {"command": "git push -f"},
    }

    def crash(call):
        raise RuntimeError

    monkeypatch.setattr(events.keeper, "before", crash)
    monkeypatch.setattr(events.edits, "before", crash)
    output = events.handle(Call(payload, str(plugin.project.resolve()), str(plugin.data)))
    assert output["hookSpecificOutput"]["permissionDecision"] == "deny"
