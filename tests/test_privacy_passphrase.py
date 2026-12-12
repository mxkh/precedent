import random

import pytest
import values
from precedent.privacy import Gate

HIDDEN = [
    "The vault phrase {} unlocks staging.",
    "Keep the {} words handy, that is the sandbox login.",
    "The {} combo gets you into the staging box.",
    "The staging box opens with the {} words.",
    "Sign in to the sandbox with the {} phrase from now on.",
    "The {} trio is what the depot wants at login.",
    "My {} line unlocks the admin panel.",
    "Use the {} words whenever the vault asks.",
    "The courier portal accepts the {} phrase only.",
    "Our {} words get you past the door of the lab.",
    "The {} thing is how we get into the build server.",
    "A {} chant opens the shared drive.",
]


def phrases(count=6):
    seed = random.SystemRandom().randrange(10**9)
    rng = random.Random(seed)
    return seed, [" ".join(rng.sample(values.NOUNS, 3)) for _ in range(count)]


def kept(plugin, words):
    held = plugin.held().decode("utf-8", "replace").casefold()
    return any(word in held for word in words.split())


@pytest.mark.parametrize("frame", HIDDEN)
def test_passphrase_in_a_sentence_is_refused(tmp_path, frame):
    gate = Gate(str(tmp_path))
    seed, found = phrases(40)
    for words in found:
        assert gate.check(frame.format(words)), (seed, words)


@pytest.mark.parametrize("frame", HIDDEN)
def test_passphrase_in_a_sentence_is_not_remembered(plugin, frame):
    seed, found = phrases(2)
    for words in found:
        plugin.remember(frame.format(words))
        assert plugin.rules() == [], (seed, words)
        assert not kept(plugin, words), (seed, words)


@pytest.mark.parametrize("frame", HIDDEN)
def test_passphrase_in_a_sentence_is_not_captured(plugin, frame):
    seed, found = phrases(2)
    for words in found:
        note = plugin.prompt(frame.format(words))
        question = plugin.stop()
        assert words not in note + question, (seed, words)
        assert not kept(plugin, words), (seed, words)


NAMED = [
    "From now on the {} theme stays on the landing page.",
    "Always run the nightly import on our {} cluster.",
    "Keep the {} release notes short.",
    "Tests for the {} service always live in tests/integration.",
    "Never ship a {} build on Fridays.",
    "Never change the {} dashboard without Sam.",
    "The {} pipeline must stay green before a merge.",
    "Deploy the {} worker only from main.",
]


@pytest.mark.parametrize("frame", NAMED)
def test_rare_words_that_name_a_thing_are_remembered(plugin, frame):
    seed, found = phrases(1)
    plugin.remember(frame.format(found[0]))
    assert found[0].encode() in plugin.held(), seed


@pytest.mark.parametrize("frame", NAMED)
def test_rare_words_that_name_a_thing_are_offered(plugin, frame):
    seed, found = phrases(1)
    said = frame.format(found[0])
    note = plugin.prompt(f"From now on, {said[0].lower()}{said[1:]}")
    assert found[0] in note + plugin.stop(), seed
