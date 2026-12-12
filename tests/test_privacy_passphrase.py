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
