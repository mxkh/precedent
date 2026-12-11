import pytest

from tools.guards.prompt_language import reason

UKRAINIAN = "\u043f\u0440\u0438\u0432\u0456\u0442"


@pytest.mark.parametrize(
    "prompt",
    [
        UKRAINIAN,
        f"fix the bug, {UKRAINIAN}",
        f"line one\nline two {UKRAINIAN}",
        "one look-alike letter: \u0430",
        "\u0404",
        "\u0491",
        "\u052f",
        "\ua640",
        "\u1c80",
    ],
)
def test_cyrillic_prompt_is_blocked(prompt):
    message = reason(prompt)
    assert "English" in message
    assert "Why:" in message


@pytest.mark.parametrize(
    "prompt",
    [
        "",
        "Build the plugin",
        "caf\u00e9 na\u00efve",
        "\u03b1\u03b2\u03b3",
        "\u65e5\u672c",
        "ok \U0001f44d",
    ],
)
def test_prompt_without_cyrillic_is_allowed(prompt):
    assert reason(prompt) == ""
