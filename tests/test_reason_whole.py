import re

import pytest

CASES = [
    (
        "Pin numpy to 1.26 because the ML image (built in March) needs it.",
        "the ML image (built in March) needs it",
    ),
    (
        "Use UTC everywhere | why: the old cron (in ops/) ran in local time",
        "the old cron (in ops/) ran in local time",
    ),
    (
        'Never rename the jobs queue | why: the consumer looks for "jobs-v2"',
        'the consumer looks for "jobs-v2"',
    ),
    (
        "Keep the v1 endpoint because partners still call it (see the 2024 contract).",
        "partners still call it (see the 2024 contract)",
    ),
    (
        'Don\'t touch billing/ — the auditor said "freeze it"',
        'the auditor said "freeze it"',
    ),
    (
        "Run the slow suite nightly, since CI (the shared runners) times out after 30 minutes.",
        "CI (the shared runners) times out after 30 minutes",
    ),
    (
        "Never edit migrations/ by hand | why: Alembic tracks them ('autogenerate' only)",
        "Alembic tracks them ('autogenerate' only)",
    ),
    (
        "Answer in English because the reviewers asked for 'plain English'",
        "the reviewers asked for 'plain English'",
    ),
]


def why(plugin):
    folders = [plugin.project / ".claude/rules/precedent", plugin.project / ".claude/precedent"]
    (path,) = [path for folder in folders for path in folder.rglob("*.md")]
    return re.search(r"^Why: (.*?)\. Agreed by", path.read_text(), re.MULTILINE).group(1)


@pytest.mark.parametrize(("line", "reason"), CASES)
def test_a_reason_with_brackets_or_a_closing_quote_is_kept_whole(plugin, line, reason):
    plugin.remember(line)
    assert why(plugin) == reason


@pytest.mark.parametrize(("line", "reason"), CASES)
def test_a_reason_said_in_the_talk_is_kept_whole(plugin, line, reason):
    plugin.prompt(f"From now on: {line}")
    plugin.stop()
    plugin.remember(line)
    assert why(plugin) == reason
