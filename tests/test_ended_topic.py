import re

import pytest
from test_ended_notice import expire

LINES = [
    ("Use ruff for formatting", "formatter"),
    ("End commit messages with [freeze] | until: end of today", "commit style"),
    ("Never run scripts/release.sh directly", "scripts/release.sh"),
    ("Don't edit vendor/ | until: end of today", "vendor"),
    ("Always answer in Ukrainian", "Ukrainian"),
    ("Run `make check` before every push", "push"),
    ('Call the staging API with the header "X-Trace: on"', "staging API header"),
    ("Leave the auth module alone", "auth module"),
]


def stored_topic(plugin):
    folders = [plugin.project / ".claude/rules/precedent", plugin.project / ".claude/precedent"]
    (path,) = [path for folder in folders for path in folder.rglob("*.md")]
    return re.search(r'^topic: "(.*)"$', path.read_text(), re.MULTILINE).group(1), path


@pytest.mark.parametrize(("line", "topic"), LINES)
def test_every_kept_rule_stores_a_plain_topic(plugin, line, topic):
    plugin.remember(line)
    stored, _ = stored_topic(plugin)
    assert stored == topic
    assert not re.search(r"[`\"'\[\]()|]", stored)


@pytest.mark.parametrize(("line", "topic"), LINES)
def test_the_ended_notice_names_the_stored_topic(plugin, line, topic):
    plugin.remember(line)
    expire(plugin)
    note = plugin.start(session="two")
    assert f"The rule about {topic} no longer applies." in note, note


@pytest.mark.parametrize(("line", "topic"), LINES)
def test_ending_a_rule_names_the_stored_topic(plugin, line, topic):
    plugin.remember(line)
    _, path = stored_topic(plugin)
    plugin.prompt(f"Drop the rule about {topic}")
    reply = plugin.skill("end", f"{path.stem} | why: done")
    assert reply.startswith(f"The rule about {topic} has ended."), reply


def test_an_old_rule_without_a_topic_is_named_in_plain_words(plugin):
    plugin.remember("Run `make check` before every push")
    _, path = stored_topic(plugin)
    path.write_text(re.sub(r'^topic: ".*"$', 'topic: ""', path.read_text(), flags=re.MULTILINE))
    expire(plugin)
    note = plugin.start(session="two")
    assert "The rule about push no longer applies." in note, note
