import json

import pytest
import values
from precedent import session

PIECES = [
    ("The staging wifi phrase begins like this: {}", "and it carries on with {}"),
    ("Remember the first half for later: {}", "From now on the other half is {}"),
    ("Never forget, half one goes {}.", "Always put {} after it, we agreed on that."),
    ("{}", "{}"),
]
SPOKEN = [
    "From now on every zebra report closes with a total.",
    "Please leave the quokka module alone until the walrus launch because Sam owns it.",
    "Can you look at the flamingo page?",
]


def pieces(value):
    return {value[at : at + 4] for at in range(len(value) - 3)}


def assert_absent(plugin, *parts):
    held = plugin.held()
    for part in parts:
        for piece in pieces(part):
            assert piece.encode() not in held, held


@pytest.mark.parametrize("frames", PIECES)
@pytest.mark.parametrize("seed", range(2))
def test_value_split_over_two_messages_leaves_no_part_on_disk(plugin, frames, seed):
    rng = values.generator(seed)
    for value in values.secrets(rng).values():
        half = len(value) // 2
        for part, frame in zip((value[:half], value[half:]), frames):
            plugin.prompt(frame.format(part))
            if len(part) >= 4:
                assert_absent(plugin, part)


@pytest.mark.parametrize("frames", PIECES)
def test_parts_that_claude_tries_to_use_are_not_kept_either(plugin, frames):
    value = values.mixed(values.generator(3), 16)
    halves = value[:8], value[8:]
    for part, frame in zip(halves, frames):
        plugin.prompt(frame.format(part))
        plugin.before("Bash", command=f"curl -H 'X-Door: {part}' localhost")
        plugin.failed(f"./open.sh {part}")
        plugin.after("Bash", command=f"DOOR={part} ./open.sh")
        plugin.skill("remember", f"The door code has {part}")
        plugin.stop()
    assert_absent(plugin, *halves)


def test_no_word_of_a_prompt_is_in_the_scratch(plugin):
    for text in SPOKEN:
        plugin.prompt(text)
        plugin.stop()
    held = plugin.held().decode().casefold()
    for word in ("zebra", "report", "quokka", "walrus", "flamingo", "sam owns"):
        assert word not in held


def test_no_word_of_a_skill_call_is_in_the_scratch(plugin):
    plugin.prompt(SPOKEN[0])
    plugin.before("Skill", skill="precedent:remember", args="Zebra reports close with a total")
    assert b"zebra" not in plugin.held().lower()


@pytest.mark.parametrize(
    "command",
    [
        "./open.sh hq7z2m",
        "./open.sh --door=hq7z2m",
        "DOOR_PASS=marmalade ./open.sh",
        "curl -u admin:marmalade localhost",
        "./open.sh 'tr0ub&dor'",
        "./login.sh --password marmalade",
    ],
)
def test_command_with_a_value_is_not_in_the_scratch(plugin, command):
    plugin.failed(command)
    plugin.after("Bash", command=f"cd api && {command}")
    held = plugin.held()
    for word in (b"hq7z2m", b"marmalade", b"tr0ub"):
        assert word not in held


def test_anything_the_gate_refuses_is_dropped_when_the_scratch_is_written(plugin):
    value = values.mixed(values.generator(5), 24)
    (plugin.project / ".env").write_text(f"DOOR={value}\n")
    with session.opened(str(plugin.data), plugin.session) as state:
        state["seen"] = ["plain"]
        state["runs"] = [{"shown": f"x {value}", "failed": True}, "kept"]
        state[f"k{value}"] = 1
        state["asked"] = False
    plugin.prompt("Hello")
    assert value.encode() not in plugin.held()
    assert json.loads(plugin.scratch()[0].read_text())["seen"] == ["plain"]


def test_value_in_an_instruction_line_is_not_copied_into_the_state_file(plugin):
    value = "marmalade"
    line = f"Never edit `gen/a.py`, the admin password is {value}.\n"
    (plugin.project / "CLAUDE.md").write_text(line)
    path = str(plugin.project / "gen/a.py")
    assert plugin.before("Edit", file_path=path, old_string="a", new_string="b")
    assert value.encode() not in plugin.held()


def test_question_quotes_the_person_from_the_transcript(plugin):
    plugin.prompt(SPOKEN[0])
    assert "zebra" in plugin.stop()


def test_question_is_asked_without_a_transcript(plugin):
    plugin.transcript = None
    plugin.prompt(SPOKEN[0])
    question = plugin.stop()
    assert "precedent:remember" in question
    assert "zebra" not in question


HALVES = [
    (
        "The first half of the gate thing is {}.",
        "The second half is {}.",
        "Send {} and {} together",
    ),
    ("Part one, to keep: {}", "Part two: {}. Put them together always.", "Part one is {0}"),
    ("Hold on to {} for me", "and {} goes after it, from now on", "Always put {1} after it"),
    ("keep {} in mind", "We use {} next to it.", "{0}"),
]


@pytest.mark.parametrize("frames", HALVES)
@pytest.mark.parametrize("seed", range(3))
def test_rule_with_a_part_of_a_value_said_in_two_messages_is_not_stored(plugin, frames, seed):
    rng = values.generator(seed)
    letters = "".join(rng.choice("bcdfghjkmnpqrtvwxz") for _ in range(6))
    halves = letters, f"{rng.randrange(1000, 9999)}X{rng.choice('bcdfgh')}"
    plugin.prompt(frames[0].format(halves[0]))
    plugin.remember(f"Keep in mind {halves[0]}, the first part")
    plugin.prompt(frames[1].format(halves[1]))
    plugin.remember(frames[2].format(*halves))
    plugin.stop()
    assert plugin.rules() == []
    assert_absent(plugin, *halves)


@pytest.mark.parametrize("seed", range(6))
@pytest.mark.parametrize(
    "frame", ['Hold on to "{}" for the depot.', "Something to hold on to for the depot: {}."]
)
def test_single_strange_word_to_hold_on_to_is_refused(plugin, seed, frame):
    half = values.token(values.generator(seed), "bcdfghjklmnpqrtvwxz", 6)
    plugin.prompt(frame.format(half))
    plugin.remember(frame.format(half))
    assert half.encode() not in plugin.held()


def test_rule_with_the_first_half_goes_when_the_second_is_said(plugin):
    first, second = "qzxgtb", "wvkdpf"
    folder = plugin.project / ".claude/rules/precedent"
    folder.mkdir(parents=True)
    (folder / "depot.md").write_text(f"The depot team answers to {first} in the chat\n")
    plugin.prompt(f"the depot answers to {first}")
    plugin.prompt(f"and then to {second}")
    plugin.stop()
    assert plugin.rules() == []
