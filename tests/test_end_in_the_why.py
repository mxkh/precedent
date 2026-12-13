import pytest


@pytest.mark.parametrize(
    "line",
    [
        "Commit messages end with [calm] | why: applies until the end of today",
        "Commit messages end with [calm] | why: Only until tonight, QA filters on it",
        "Commit messages end with [calm] | why: it is in force until the end of today",
    ],
)
def test_a_why_that_only_gives_the_end_becomes_the_end(plugin, line):
    plugin.remember(line)
    folder = plugin.project / ".claude/precedent/moments"
    (path,) = folder.glob("*.md")
    text = path.read_text()
    assert 'until_date: ""' not in text, text


def test_a_reason_that_mentions_until_is_still_a_reason(plugin):
    plugin.remember("Pin numpy | why: the image stays broken until the vendor ships 2.1")
    text = "".join(path.read_text() for path in plugin.project.rglob("*.md"))
    assert 'until: ""' in text
