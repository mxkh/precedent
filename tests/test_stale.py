import json
import subprocess

import pytest


def git(plugin, *arguments):
    identity = ["-c", "user.email=dana@localhost", "-c", "user.name=Dana"]
    subprocess.run(
        ["git", "-C", str(plugin.project), *identity, *arguments], check=True, capture_output=True
    )


def commit(plugin):
    git(plugin, "add", "-A")
    git(plugin, "commit", "-q", "-m", "Change")


def write(plugin, name, text="some text\nthat is long enough\nto be found again\n"):
    path = plugin.project / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


@pytest.fixture
def project(plugin):
    write(plugin, "CLAUDE.md", "# Shop\n\n- Prices live in `shop/prices.py`.\n- Be nice.\n")
    write(plugin, "shop/prices.py")
    commit(plugin)
    return plugin


def test_nothing_to_say_while_the_file_is_there(project):
    assert project.start(session="two") == ""


def test_deleted_file_is_named_with_its_line(project):
    (project.project / "shop/prices.py").unlink()
    commit(project)
    note = project.start(session="two")
    assert "shop/prices.py" in note
    assert "CLAUDE.md" in note
    assert "Prices live in" in note
    assert len(note) <= 800


@pytest.mark.parametrize("committed", [True, False])
def test_renamed_file_gives_the_new_path(project, committed):
    git(project, "mv", "shop/prices.py", "shop/money.py")
    if committed:
        commit(project)
    note = project.start(session="two")
    assert "shop/money.py" in note
    assert "renamed" in note


def test_file_moved_without_git_is_found_by_its_name(project):
    write(project, "core/prices.py")
    (project.project / "shop/prices.py").unlink()
    assert "core/prices.py" in project.start(session="two")


def test_move_in_the_session_is_noticed_at_once(project):
    (project.project / "shop/prices.py").rename(project.project / "shop/money.py")
    note = project.after("Bash", command="mv shop/prices.py shop/money.py")
    assert "CLAUDE.md" in note
    assert "shop/money.py" in note
    assert project.after("Bash", command="mv shop/prices.py shop/money.py") == ""


def test_folder_move_in_the_session_is_noticed(project):
    (project.project / "shop").rename(project.project / "store")
    note = project.after("Bash", command="git mv shop store")
    assert "store/prices.py" in note


def test_other_commands_say_nothing(project):
    (project.project / "shop/prices.py").unlink()
    assert project.after("Bash", command="ls") == ""


def test_one_note_a_line_a_session(project):
    (project.project / "shop/prices.py").unlink()
    assert project.start(session="two")
    assert project.start(source="resume", session="two") == ""


def test_kept_rule_is_checked_too(project):
    (project.project / "CLAUDE.md").write_text("- Be nice.\n")
    project.remember("Read shop/prices.py before changing a price")
    (project.project / "shop/prices.py").unlink()
    commit(project)
    assert "read-shop-prices-py" in project.start(session="two")


def test_script_gone_from_package_json(plugin):
    write(plugin, "CLAUDE.md", "- Check types with `npm run types`.\n")
    write(plugin, "package.json", json.dumps({"scripts": {"types": "tsc", "lint": "eslint"}}))
    commit(plugin)
    assert plugin.start(session="two") == ""
    write(plugin, "package.json", json.dumps({"scripts": {"lint": "eslint"}}))
    commit(plugin)
    assert "npm run types" in plugin.start(session="three")


@pytest.mark.parametrize(
    "line",
    [
        "- Prices live in `shop/nowhere.py`.",
        "- Secrets live in `config/local.yml`, which is yours to make.",
        "- Create `shop/prices.py` for every price list.",
        "- `shop/prices.py` was removed, use the database.",
        "- See https://example.com/shop/prices.py for more.",
        "- Run `npm run nothing`.",
        "- Tests live in `tests/**/*.py`.",
        "- We use Node.js, Vue.js and e.g. v1.2.",
        "- The other repo has `../other/shop/prices.py`.",
        "- Logs go to /var/log/shop.log",
    ],
)
def test_what_is_never_flagged(plugin, line):
    write(plugin, "CLAUDE.md", f"{line}\n")
    write(plugin, "shop/prices.py")
    commit(plugin)
    (plugin.project / "shop/prices.py").unlink()
    commit(plugin)
    assert plugin.start(session="two") == ""


def test_nested_instructions_are_read_from_their_folder(plugin):
    write(plugin, "shop/CLAUDE.md", "- Prices live in `prices.py`.\n")
    write(plugin, "shop/prices.py")
    commit(plugin)
    assert plugin.start(session="two") == ""
    git(plugin, "mv", "shop/prices.py", "shop/money.py")
    assert "shop/money.py" in plugin.start(session="three")


def test_bare_name_that_exists_elsewhere_is_fine(plugin):
    write(plugin, "CLAUDE.md", "- Prices live in `prices.py`.\n")
    write(plugin, "shop/prices.py")
    commit(plugin)
    assert plugin.start(session="two") == ""


def test_project_without_git_is_never_flagged(project):
    subprocess.run(["rm", "-rf", str(project.project / ".git")], check=True)
    (project.project / "shop/prices.py").unlink()
    assert project.start(session="two") == ""
