import datetime

TODAY = datetime.date.today().isoformat()


def test_typed_command_lists_rules_with_their_breaks(plugin):
    plugin.remember("Never force-push | why: it lost work")
    plugin.remember("Use ruff for formatting")
    plugin.before("Bash", command="git push -f")
    plugin.before("Bash", command="git push --force")
    note = plugin.prompt("/precedent:rules")
    assert "2 in all" in note
    assert f"`never-force-push`: Never force-push. (agreed by Dana on {TODAY}; today" in note
    assert f"stopped a break 2 times, last on {TODAY}" in note
    assert "a reminder only" in note


def test_the_skill_gives_the_same_list(plugin):
    plugin.remember("Use ruff for formatting")
    fields = {"skill": "precedent:rules"}
    assert plugin.before("Skill", **fields) == ""
    assert "use-ruff-for-formatting" in plugin.after("Skill", **fields)


def test_age_is_given_in_days(plugin):
    plugin.remember("Use ruff for formatting")
    (path,) = plugin.rules()
    old = (datetime.date.today() - datetime.timedelta(days=40)).isoformat()
    path.write_text(path.read_text().replace(TODAY, old))
    assert "40 days old" in plugin.prompt("/precedent:rules")


def test_an_empty_project_says_so_and_stays_empty(plugin):
    assert "No rules" in plugin.prompt("/precedent:rules")
    assert [name for name in plugin.files() if name.startswith(".claude")] == []


def test_a_long_list_is_cut_with_a_count(plugin):
    for number in range(4):
        plugin.remember(f"Name widget{number} files after what they draw in folder{number}")
    folder = plugin.project / ".claude/rules/precedent"
    text = plugin.rules()[0].read_text()
    for number in range(60):
        (folder / f"rule-{number:02}.md").write_text(text)
    note = plugin.prompt("/precedent:rules")
    assert "more in .claude/rules/precedent" in note
    assert len(note) <= 6200
