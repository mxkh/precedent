import pytest

BREAKS = [" - ", " \u2013 ", "\u2013", " \u2014 ", "\u2014", " -- ", "--", ", so ", " so ", "; "]
RULES = [
    (
        "Never run scripts/release.sh directly",
        "it runs git push --tags to the public repo",
        'ban: "run:scripts/release.sh"',
    ),
    ("Don't edit gen/ by hand", "the generator rewrites every file there", "gen/"),
    (
        "Never call rm -rf on the cache folder",
        "the cache holds the only copy of the fixtures",
        "rm -rf",
    ),
]


def body(text):
    return text.split("---\n")[2].splitlines()[0]


@pytest.mark.parametrize("cut", BREAKS)
@pytest.mark.parametrize(("rule", "why", "ban"), RULES)
def test_every_dash_and_so_split_the_reason_off(plugin, cut, rule, why, ban):
    plugin.remember(f"{rule}{cut}{why}.")
    (path,) = [*plugin.rules(), *(plugin.project / ".claude/precedent/moments").glob("*.md")]
    text = path.read_text()
    assert body(text) == f"{rule}.", (cut, body(text))
    assert f"Why: {why}." in text
    assert ban in text.split("---\n")[1]


@pytest.mark.parametrize("cut", BREAKS)
def test_ban_never_comes_from_the_reason(plugin, cut):
    plugin.remember(f"Never run scripts/release.sh directly{cut}it calls git push --force.")
    head = plugin.rules()[0].read_text().split("---\n")[1]
    assert 'ban: "run:scripts/release.sh"' in head
    assert "push" not in head


@pytest.mark.parametrize(
    "line",
    [
        "Keep the read-only replica out of migrations.",
        "Use the well-known port list from ports.md.",
        "Run the end-to-end suite before every release.",
    ],
)
def test_hyphen_inside_a_word_is_no_break(plugin, line):
    plugin.remember(line)
    text = plugin.rules()[0].read_text()
    assert body(text) == line


@pytest.mark.parametrize(
    ("line", "ban"),
    [
        ("Never run git push --force on main.", "push"),
        ("Don't run npm publish --dry-run=false.", "npm publish"),
    ],
)
def test_command_flags_are_no_break(plugin, line, ban):
    plugin.remember(line)
    text = plugin.rules()[0].read_text()
    assert body(text) == line
    assert ban in text.split("---\n")[1]


@pytest.mark.parametrize(
    ("line", "rule", "why"),
    [
        (
            "Leave shop/vendor.py alone, so upstream patches keep applying.",
            "Leave shop/vendor.py alone.",
            "upstream patches keep applying",
        ),
        (
            "Pin numpy to 1.26 so older wheels still install.",
            "Pin numpy to 1.26.",
            "older wheels still install",
        ),
        (
            "Don't edit gen/ \u2014 generated code gets rewritten nightly.",
            "Don't edit gen/.",
            "generated code gets rewritten nightly",
        ),
    ],
)
def test_reason_after_a_break_needs_no_pronoun(plugin, line, rule, why):
    plugin.remember(line)
    (path,) = plugin.rules()
    text = path.read_text()
    assert body(text) == rule
    assert f"Why: {why}." in text


def test_reason_in_a_later_sentence_is_split_off(plugin):
    plugin.remember("Don't touch shop/vendor.py. Leave it alone so upstream patches keep applying.")
    text = plugin.rules()[0].read_text()
    assert body(text) == "Don't touch shop/vendor.py. Leave it alone."
    assert "Why: upstream patches keep applying." in text


def test_reason_in_closing_brackets_is_split_off(plugin):
    plugin.remember("Never run scripts/release.sh directly (it pushes tags to the public repo).")
    text = plugin.rules()[0].read_text()
    assert body(text) == "Never run scripts/release.sh directly."
    assert "Why: it pushes tags to the public repo." in text


def test_example_in_closing_brackets_stays(plugin):
    plugin.remember("Prefix commit messages with [hotfix] (e.g. [hotfix] Fix login).")
    (path,) = [*plugin.rules(), *(plugin.project / ".claude/precedent/moments").glob("*.md")]
    text = path.read_text()
    assert "(e.g. [hotfix] Fix login)" in body(text)
