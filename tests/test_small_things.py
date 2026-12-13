import pytest


@pytest.mark.parametrize(
    ("said", "line"),
    [
        ("From now on we format with ruff, line length 100.", "Format with ruff, line length 100"),
        (
            "Never edit vendor/ from now on, upgrades overwrite it.",
            "Never edit vendor/ | why: upgrades overwrite it",
        ),
        ("Rule: keep prices in integer cents, floats caused bugs.", "Keep prices in integer cents"),
    ],
)
def test_no_reminder_for_a_rule_already_saved(plugin, said, line):
    plugin.prompt(said)
    plugin.remember(line)
    told = plugin.stop()
    assert "not recorded yet" not in told
    assert "Nothing has recorded" not in told


@pytest.mark.parametrize(
    "line",
    [
        "Use pnpm for installs (we used npm until last month)",
        "Keep docs/ frozen for edits (Sam is away until Friday anyway)",
        "Run the linter before each push (it was slow until we cached it)",
        "Use ruff for formatting (black was fine until the 2.0 release, though)",
    ],
)
def test_side_remark_in_parentheses_is_not_an_end(plugin, line):
    plugin.remember(line)
    text = plugin.rules()[0].read_text()
    assert 'until: ""' in text
    assert 'until_date: ""' in text


@pytest.mark.parametrize(
    "lines",
    [
        ["Use ruff for formatting", "Use ruff for formatting"],
        ["Use ruff for formatting.", "use ruff for formatting"],
        ["Never edit vendor/ | why: upgrades overwrite it", "Never edit vendor/"],
        ["Keep prices in integer cents, floats caused bugs", "Keep prices in integer cents"],
    ],
)
def test_same_rule_is_saved_once(plugin, lines):
    for line in lines:
        plugin.remember(line)
    assert len(plugin.rules()) == 1


def test_same_rule_from_capture_and_remember_is_saved_once(plugin):
    plugin.prompt("From now on use ruff for formatting.")
    plugin.remember("Use ruff for formatting")
    plugin.stop()
    plugin.prompt("Again: use ruff for formatting, please.")
    plugin.remember("Use ruff for formatting")
    assert len(plugin.rules()) == 1


@pytest.mark.parametrize(
    ("said", "line"),
    [
        ("Rule: keep prices in integer cents, floats caused bugs.", "Store money as integer cents"),
        ("From now on we format with ruff, line length 100.", "Ruff is the formatter (100 chars)"),
        (
            "heads up, the vendor folder is off limits, we pull it from upstream",
            "Do not modify files under vendor/",
        ),
    ],
)
def test_no_reminder_when_the_rule_was_saved_in_other_words(plugin, said, line):
    plugin.prompt(said)
    plugin.remember(line)
    told = plugin.stop()
    assert "not recorded yet" not in told
    assert "Nothing has recorded" not in told


@pytest.mark.parametrize(
    ("first", "again"),
    [
        ("Use ruff for formatting", "From now on we format with ruff."),
        ("Never edit vendor/", "Reminder: never edit vendor/, ok?"),
    ],
)
def test_no_reminder_for_a_rule_saved_before(plugin, first, again):
    plugin.remember(first)
    plugin.stop()
    plugin.start(session="later")
    told = plugin.prompt(again) + plugin.stop()
    assert "not recorded yet" not in told
    assert "Nothing has recorded" not in told


@pytest.mark.parametrize(
    "lines",
    [
        ["Use ruff for formatting", "Format code with ruff"],
        ["Keep prices in integer cents", "Store money as integer cents"],
        ["Never edit vendor/", "Do not modify files under vendor/"],
    ],
)
def test_same_rule_in_other_words_is_saved_once(plugin, lines):
    for line in lines:
        plugin.remember(line)
    assert len(plugin.rules()) == 1


@pytest.mark.parametrize(
    "line",
    [
        "Keep docs/ frozen (until the 3.0 release)",
        "Keep docs/ frozen (till the 3.0 release is out)",
    ],
)
def test_end_given_in_parentheses_is_still_an_end(plugin, line):
    plugin.remember(line)
    assert 'until: "the 3.0 release' in plugin.rules()[0].read_text()


def test_side_remark_inside_a_given_end_is_dropped(plugin):
    plugin.prompt("Never rebase shared branches, CI keeps failing until the cache is rebuilt.")
    plugin.remember(
        "Never rebase shared branches. Until: the cache is rebuilt (CI keeps failing until then)."
    )
    text = plugin.rules()[0].read_text()
    assert "then)" not in text
    assert 'until: ""' in text


@pytest.mark.parametrize(
    ("line", "rule"),
    [
        (
            "Dates go through dayjs from now on (replacing moment, which is being dropped). "
            "Keep UTC.",
            "Dates go through dayjs from now on (replacing moment, which is being dropped). "
            "Keep UTC.",
        ),
        (
            "Use pnpm, which is faster.",
            "Use pnpm.",
        ),
    ],
)
def test_relative_clause_is_not_a_cut_reason(plugin, line, rule):
    plugin.remember(line)
    text = plugin.rules()[0].read_text()
    assert f"\n{rule}\n" in text


def test_rule_already_in_claude_md_is_not_saved_again(plugin):
    (plugin.project / "CLAUDE.md").write_text(
        "# Shop\n\n- Dates: use dayjs for every date, always in UTC (moment is dropped).\n"
    )
    told = plugin.remember(
        "Dates go through dayjs from now on (replacing moment, which is being dropped)."
    )
    assert plugin.rules() == []
    assert "already written in" in told


def test_rule_that_changes_claude_md_asks_for_the_edit(plugin):
    (plugin.project / "CLAUDE.md").write_text(
        "# Shop\n\n- Dates: use moment for every date, always in UTC.\n"
    )
    told = plugin.remember("Dates go through dayjs from now on (replacing moment).")
    assert plugin.rules() == []
    assert "Replacing that line with an Edit" in told
