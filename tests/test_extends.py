import pytest

KEPT = "Use ruff for formatting."


@pytest.mark.parametrize(
    "said",
    [
        "Keep using ruff for formatting.",
        "Remember, we use ruff for formatting.",
        "From now on, use ruff for formatting.",
    ],
)
def test_true_repeat_is_already_recorded(plugin, said):
    plugin.remember(KEPT)
    told = plugin.prompt(said)
    assert "Nothing has recorded it" not in told
    assert "updates the kept rule" not in told


@pytest.mark.parametrize(
    "said",
    [
        "Use ruff for formatting, with a line length of 100.",
        "Use ruff for formatting and isort for imports.",
        "Use ruff for formatting, also on the scripts folder.",
        "Use ruff for formatting, and run it with --preview.",
    ],
)
def test_new_detail_offers_to_update_the_kept_rule(plugin, said):
    plugin.remember(KEPT)
    told = plugin.prompt(said)
    assert 'updates the kept rule "Use ruff for formatting."' in told
    assert "| replaces: use-ruff-for-formatting" in told


def test_new_number_on_a_limit_offers_to_update(plugin):
    plugin.remember("Pull requests must stay under 400 changed lines.")
    told = plugin.prompt("Pull requests must stay under 300 changed lines.")
    assert "updates the kept rule" in told


def test_updating_keeps_one_rule_with_the_new_detail(plugin):
    plugin.remember(KEPT)
    plugin.remember(
        "Use ruff for formatting, with a line length of 100 | replaces: use-ruff-for-formatting"
    )
    kept = [rule.read_text() for rule in plugin.rules()]
    assert len(kept) == 1
    assert "100" in kept[0]
