import pytest


@pytest.mark.parametrize(
    "line",
    [
        "tests/ never import from shop/orders.py directly, because that module is private.",
        "Keep billing internals out of the docs, since that code is confidential.",
        "Never log request bodies, they are secret.",
        "Don't publish the roadmap file; it is private and internal.",
    ],
)
def test_privacy_words_in_a_reason_are_kept_as_words(plugin, line):
    plugin.remember(line)
    (path,) = plugin.rules()
    text = path.read_text()
    assert "[withheld]" not in text


@pytest.mark.parametrize(
    ("line", "folder"),
    [
        ("tests/ never import from shop/orders.py directly.", "tests/**"),
        ("shop/ uses Decimal for money.", "shop/**"),
        ("Convention: tests/ never import from shop/orders.py directly.", "tests/**"),
    ],
)
def test_a_rule_that_starts_with_a_path_keeps_its_case(plugin, line, folder):
    (plugin.project / "tests").mkdir(exist_ok=True)
    plugin.remember(line)
    (path,) = plugin.rules()
    text = path.read_text()
    assert f'"{folder}"' in text
    assert text.split("---\n")[2].startswith(line.removeprefix("Convention: "))
