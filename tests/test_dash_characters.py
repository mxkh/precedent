import pytest

HYPHENS = ["-", "\u2010", "\u2011"]
DASHES = ["\u2012", "\u2013", "\u2014", "\u2015", "\u2212", "\ufe58", "--"]
BREAKS = [
    *[(left, dash, right) for dash in HYPHENS + DASHES for left, right in [(" ", " "), ("", " ")]],
    *[("", dash, "") for dash in DASHES + HYPHENS],
    *[(" ", dash, "") for dash in DASHES if dash != "--"],
]


def every_rule(plugin):
    return [*plugin.rules(), *(plugin.project / ".claude/precedent/moments").glob("*.md")]


def body(text):
    return text.split("---\n")[2].splitlines()[0]


@pytest.mark.parametrize(("left", "dash", "right"), BREAKS, ids=repr)
def test_every_dash_character_splits_the_reason_and_the_ban(plugin, left, dash, right):
    plugin.remember(
        f"Never run scripts/release.sh directly{left}{dash}{right}it calls git push --force."
    )
    (path,) = every_rule(plugin)
    text = path.read_text()
    assert body(text) == "Never run scripts/release.sh directly.", body(text)
    assert "Why: it calls git push --force." in text
    head = text.split("---\n")[1]
    assert 'ban: "run:scripts/release.sh"' in head


@pytest.mark.parametrize("dash", HYPHENS + DASHES, ids=repr)
def test_every_dash_character_ends_an_end_condition(plugin, dash):
    plugin.remember(
        f"Leave shop/orders.py alone until the audit is merged {dash} it rewrites totals."
    )
    (path,) = every_rule(plugin)
    text = path.read_text()
    assert 'until: "the audit is merged"' in text, text


@pytest.mark.parametrize(
    "line",
    [
        "Keep the read-only replica out of migrations.",
        "Keep the read\u2010only replica out of migrations.",
        "Run the end\u2011to\u2011end suite nightly.",
        "Run pytest with -x on the slow suite.",
    ],
)
def test_a_hyphen_inside_a_word_stays(plugin, line):
    plugin.remember(line)
    (path,) = every_rule(plugin)
    assert body(path.read_text()) == line


@pytest.mark.parametrize(
    ("first", "second"),
    [
        ("Never run scripts/release.sh directly.", "Don't execute scripts/release.sh by hand."),
        ("Don't edit vendor/ at all.", "Never touch anything in vendor/."),
        ("Never force-push to main.", "No force pushes onto main, ever."),
    ],
)
def test_two_wordings_with_the_same_ban_keep_one_rule(plugin, first, second):
    plugin.remember(first)
    plugin.remember(second)
    plugin.remember(second)
    assert len(every_rule(plugin)) == 1


@pytest.mark.parametrize(
    "line", ["Never run calc.py as a script.", "Don't run calc.py like a script, import it."]
)
def test_a_ban_names_only_the_command(plugin, line):
    (plugin.project / "calc.py").write_text("x = 1\n")
    plugin.remember(line)
    (path,) = every_rule(plugin)
    assert 'ban: "run:calc.py"' in path.read_text()


@pytest.mark.parametrize("dash", HYPHENS, ids=repr)
@pytest.mark.parametrize(
    ("said", "reason"),
    [
        ("because it skips the checks", "it skips the checks"),
        ("they bypass the review queue", "they bypass the review queue"),
        ("otherwise prod drifts", "prod drifts"),
    ],
)
def test_a_hyphen_without_spaces_splits_the_reason_off_and_never_becomes_the_ban(
    plugin, dash, said, reason
):
    plugin.remember(f"Never run scripts/deploy.sh by hand{dash}{said}.")
    (path,) = every_rule(plugin)
    text = path.read_text()
    assert body(text) == "Never run scripts/deploy.sh by hand.", body(text)
    assert f"Why: {reason}." in text
    assert 'ban: "run:scripts/deploy.sh"' in text.split("---\n")[1]
