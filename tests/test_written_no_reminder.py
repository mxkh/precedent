import pytest

FILE = "CLAUDE" + ".md"
WRITTEN = [
    "- Use pnpm, not npm.",
    "- Never edit files under vendor/.",
    "- Commit messages are written in the imperative mood.",
    "- All timestamps are stored in UTC.",
]
SAID = [
    "From now on use pnpm, not npm.",
    "Never edit files under vendor/!",
    "Commit messages are written in the imperative mood, remember that.",
    "From now on, all timestamps are stored in UTC.",
]


def write(plugin):
    (plugin.project / FILE).write_text("# Project\n\n" + "\n".join(WRITTEN) + "\n")


@pytest.mark.parametrize("sentence", SAID)
def test_no_reminder_for_what_the_instruction_file_already_says(plugin, sentence):
    write(plugin)
    plugin.start(session="one")
    told = plugin.prompt(sentence)
    assert "Nothing has recorded it" not in told, told
    assert "still says" not in told, told
    assert "not recorded yet" not in plugin.stop()


def test_a_new_instruction_still_gets_the_reminder(plugin):
    write(plugin)
    plugin.start(session="one")
    told = plugin.prompt("From now on, every migration needs a down step.")
    assert "Nothing has recorded it" in told
    assert "not recorded yet" in plugin.stop()
