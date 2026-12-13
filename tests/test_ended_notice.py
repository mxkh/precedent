import datetime

import pytest

YESTERDAY = (datetime.date.today() - datetime.timedelta(days=1)).isoformat()


def expire(plugin):
    folders = [plugin.project / ".claude/rules/precedent", plugin.project / ".claude/precedent"]
    for path in [path for folder in folders for path in folder.rglob("*.md")]:
        text = path.read_text()
        start = text.index("until_date:")
        end = text.index("\n", start)
        path.write_text(f'{text[:start]}until_date: "{YESTERDAY}"{text[end:]}')


@pytest.mark.parametrize(
    ("line", "instruction", "topic"),
    [
        ("Use ruff for formatting", "Use ruff", "formatter"),
        ("End commit messages with [freeze] | until: end of today", "[freeze]", "commit"),
        ("Never run scripts/release.sh directly", "Never run", "scripts/release.sh"),
        ("Don't edit vendor/ | until: end of today", "Don't edit", "vendor"),
        ("Always answer in Ukrainian", "Always answer", "Ukrainian"),
    ],
)
def test_ended_rule_is_named_by_topic_only(plugin, line, instruction, topic):
    plugin.remember(line)
    expire(plugin)
    note = plugin.start(session="two")
    assert "no longer applies" in note
    assert topic in note
    assert instruction not in note


@pytest.mark.parametrize(
    ("line", "instruction", "topic"),
    [
        ("Leave the auth module alone", "Leave the auth", "auth module"),
        ("Prefix commit messages with [hotfix]", "[hotfix]", "commit style"),
    ],
)
def test_ending_a_rule_names_only_its_topic(plugin, line, instruction, topic):
    plugin.remember(line)
    (path,) = [
        *plugin.rules(),
        *(plugin.project / ".claude/precedent/moments").glob("*.md"),
    ]
    reply = plugin.skill("end", f"{path.stem} | why: done")
    assert "no longer applies" in reply
    assert topic in reply
    assert instruction not in reply
