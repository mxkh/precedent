import pytest

FIRST = "Use ruff for formatting."
SAME = [
    "Use ruff for formatting.",
    "Use ruff for formatting",
    "use ruff for formatting!",
    "Use ruff for formatting;",
    "Use ruff, for formatting.",
    "- Use ruff for formatting.",
    "* Use ruff for formatting.",
    "1. Use ruff for formatting.",
    '"Use ruff for formatting."',
    "`Use ruff for formatting.`",
    "Use ruff for formatting...",
    "Use ruff for formatting \u2014",
    "**Use ruff for formatting.**",
    "Use  ruff   for formatting .",
    "Use ruff for formatting | why: not given",
]


def every_rule(plugin):
    return [*plugin.rules(), *(plugin.project / ".claude/precedent/moments").glob("*.md")]


@pytest.mark.parametrize("again", SAME)
def test_same_instruction_twice_keeps_one_rule(plugin, again):
    plugin.remember(FIRST)
    plugin.remember(again)
    assert len(every_rule(plugin)) == 1


@pytest.mark.parametrize("again", SAME)
def test_same_instruction_in_one_call_keeps_one_rule(plugin, again):
    plugin.skill("remember", f"{FIRST}\n{again}")
    assert len(every_rule(plugin)) == 1


def test_same_instruction_with_an_end_keeps_one_rule(plugin):
    plugin.remember("Don't edit vendor/ | until: end of today")
    plugin.remember("Don't edit vendor/. | until: end of today")
    assert len(every_rule(plugin)) == 1


def test_different_instructions_keep_two_rules(plugin):
    plugin.remember(FIRST)
    plugin.remember("Use ruff for linting.")
    assert len(every_rule(plugin)) == 2


REASONED = "Never run scripts/release.sh directly"
WHY = "it pushes tags to the public repo"
JOINS = [
    " - ",
    " \u2013 ",
    "\u2014",
    " -- ",
    ", because ",
    " because ",
    "; ",
    ": ",
    ". ",
    ", since ",
    " | why: ",
    " (",
]


@pytest.mark.parametrize("first", JOINS)
@pytest.mark.parametrize("second", JOINS)
def test_same_instruction_with_any_reason_mark_keeps_one_rule(plugin, first, second):
    plugin.remember(f"{REASONED}{first}{WHY}{')' if first == ' (' else ''}.")
    plugin.remember(f"{REASONED}{second}{WHY}{')' if second == ' (' else ''}.")
    assert len(every_rule(plugin)) == 1


@pytest.mark.parametrize("first", JOINS)
def test_reason_given_once_and_left_out_once_keeps_one_rule(plugin, first):
    plugin.remember(f"{REASONED}{first}{WHY}{')' if first == ' (' else ''}.")
    plugin.remember(f"{REASONED}.")
    assert len(every_rule(plugin)) == 1


@pytest.mark.parametrize("first", JOINS)
def test_one_call_with_both_marks_keeps_one_rule(plugin, first):
    plugin.skill(
        "remember",
        f"{REASONED}{first}{WHY}{')' if first == ' (' else ''}.\n{REASONED} - {WHY}.",
    )
    assert len(every_rule(plugin)) == 1


@pytest.mark.parametrize(
    ("first", "again"),
    [
        (
            "tests/ must never import from shop/orders.py directly, because that module "
            "is internal.",
            "tests/ never import from shop/orders.py directly. shop/orders.py is internal, so "
            "tests go through the shop package instead.",
        ),
        ("Always use ruff for formatting.", "Use ruff for formatting, please."),
        ("We should never commit to main directly.", "Never commit to main directly!"),
    ],
)
def test_same_instruction_with_filler_words_keeps_one_rule(plugin, first, again):
    plugin.remember(first)
    plugin.remember(again)
    assert len(every_rule(plugin)) == 1
