import json

import pytest
import values
from precedent import session
from precedent.privacy import Gate
from precedent.scan import scan
from precedent.store import Rule, Store

SECRET = values.mixed(values.generator(), 20)
TEXT = f"Always pass {SECRET} to the client"


@pytest.fixture
def stored(plugin):
    store = Store(str(plugin.project), Gate(str(plugin.project)))
    store.add(Rule(text="Use ruff", who="Dana"))
    return store


def leak(plugin):
    (plugin.project / ".env").write_text(f"SOME_VALUE={SECRET}\n")


def trace(plugin):
    folders = [plugin.project, plugin.data]
    paths = [path for folder in folders for path in folder.rglob("*") if path.is_file()]
    return [
        path
        for path in paths
        if path.name != ".env" and SECRET in path.read_text("utf-8", "replace")
    ]


@pytest.mark.parametrize("event", ["Stop", "SessionEnd", "SessionStart"])
@pytest.mark.parametrize("where", ["rule", "moment", "archive"])
def test_value_added_to_env_later_purges_the_file(plugin, event, where):
    store = Store(str(plugin.project), Gate(str(plugin.project)))
    moment = "writing notes" if where == "moment" else ""
    saved = store.add(Rule(text="Use blue", who="Dana", moment=moment))
    path = store.file(saved)
    if where == "archive":
        store.end(saved, "done")
        path = next((plugin.project / ".claude/precedent/archive").glob("*.md"))
    with open(path, "a") as file:
        file.write(TEXT)
    leak(plugin)
    output = json.dumps(plugin.send(event))
    assert trace(plugin) == []
    assert SECRET not in output


def test_other_rules_stay(plugin, stored):
    bad = stored.add(Rule(text="Use blue", who="Dana"))
    with open(stored.file(bad), "a") as file:
        file.write(TEXT)
    leak(plugin)
    plugin.stop()
    assert [item.id for item in stored.active()] == ["use-ruff"]


def test_only_a_code_and_a_date_are_kept(plugin, stored):
    bad = stored.add(Rule(text="Use blue", who="Dana"))
    with open(stored.file(bad), "a") as file:
        file.write(TEXT)
    leak(plugin)
    plugin.stop()
    (purge,) = stored.state()["purges"]
    assert sorted(purge) == ["code", "date"]


def test_scratch_with_the_value_is_removed(plugin):
    with session.opened(str(plugin.data), plugin.session) as state:
        state["x"] = [TEXT]
    leak(plugin)
    plugin.stop()
    assert trace(plugin) == []


def test_line_added_to_claude_md_is_removed_and_others_stay(plugin):
    leak(plugin)
    path = plugin.project / "CLAUDE.md"
    before = f"# Mine\r\n\r\nkeep {SECRET[:4]}\n\tTabs  \nown line with {SECRET}\n"
    path.write_bytes(before.encode())
    plugin.before("Bash", command="cat notes >> CLAUDE.md")
    path.write_bytes((before + TEXT + "\nUse ruff.\n").encode())
    plugin.after("Bash", command="cat notes >> CLAUDE.md")
    assert path.read_bytes() == (before + "Use ruff.\n").encode()


def test_claude_md_the_session_did_not_touch_is_left_alone(plugin):
    leak(plugin)
    path = plugin.project / "CLAUDE.md"
    path.write_text(TEXT)
    for event in ("SessionStart", "Stop", "SessionEnd"):
        plugin.send(event)
    assert path.read_text() == TEXT


@pytest.mark.parametrize("name", ["CLAUDE.md", "CLAUDE.local.md", "AGENTS.md", "api/CLAUDE.md"])
@pytest.mark.parametrize("tool", ["Edit", "Write"])
def test_edit_that_puts_a_value_in_an_instruction_file_is_refused(plugin, name, tool):
    leak(plugin)
    path = str(plugin.project / name)
    fields = {"new_string": TEXT, "old_string": "a"} if tool == "Edit" else {"content": TEXT}
    reason = plugin.before(tool, file_path=path, **fields)
    assert reason
    assert SECRET not in reason
    assert not plugin.before(tool, file_path=path, **dict.fromkeys(fields, "Use ruff"))


def test_existing_value_in_a_rewritten_file_does_not_block_the_rewrite(plugin):
    leak(plugin)
    path = plugin.project / "CLAUDE.md"
    path.write_text(TEXT + "\n")
    content = TEXT + "\nUse ruff.\n"
    assert plugin.before("Write", file_path=str(path), content=content) == ""


def test_ordinary_file_edit_is_not_gated(plugin):
    leak(plugin)
    assert plugin.before("Write", file_path=str(plugin.project / "x.py"), content=TEXT) == ""


def test_scan_reports_the_number_of_purges(plugin, stored):
    assert scan(str(plugin.project), "", Gate(str(plugin.project))) == 0
