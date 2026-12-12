import pathlib
import random

import pytest
from precedent.privacy import Gate

COMMON = (
    "happy orange cloud river table window garden yellow simple quiet early bright silver "
    "little summer winter apple green paper music friend water stone light house morning "
    "number letter purple forest candle pillow dragon rabbit ocean planet circle mirror "
    "pocket ladder violet golden gentle sudden"
).split()
FRAMES = [
    "Log in to staging with the {} phrase.",
    "The vault phrase {} unlocks staging.",
    "Keep the {} words handy, that is the sandbox login.",
    "Sign in to the admin panel with {}.",
    "The staging password is {}.",
    "Unlock the depot box using {}, always.",
    "Our sandbox login: {}",
    "Use {} as the passphrase for the backup drive.",
    "The credentials for the lab are {}.",
    "Always enter {} when the vault asks for its key.",
    "The API token is {}, keep it for later.",
    "Remember the {} passphrase for the build server.",
    "Sign in with {} from now on.",
    "The release box opens with {} as its secret.",
    "Use the shared drive, because the login there is {}.",
    "Deploy from main only, since {} is the secret for the release box.",
    "Always deploy staging from main. Reason: our sign-in there is {}.",
    "Keep main green; the reason is that our sign in there is {}.",
    "The log-in for the qa box is {}.",
    "Its unlock phrase: {}.",
    "The staging login is called {} now.",
    "Rename the vault passphrase to {}.",
]


def styled(rng, words):
    style = rng.choice(["lower", "title", "upper", "mixed"])
    if style == "title":
        return [word.title() for word in words]
    if style == "upper":
        return [word.upper() for word in words]
    if style == "mixed":
        return [rng.choice([word, word.title(), word.upper()]) for word in words]
    return words


def values(count):
    seed = random.SystemRandom().randrange(10**9)
    rng = random.Random(seed)
    found = []
    for _ in range(count):
        words = styled(rng, rng.sample(COMMON, rng.randrange(2, 6)))
        found.append(" ".join(words))
    return seed, found


def held(plugin, value):
    kept = plugin.held().decode("utf-8", "replace").casefold()
    plain = [word.casefold() for word in value.split()]
    return any(f"{one} {two}" in kept for one, two in zip(plain, plain[1:], strict=False))


@pytest.mark.parametrize("frame", FRAMES)
def test_value_introduced_as_a_credential_is_refused(tmp_path, frame):
    gate = Gate(str(tmp_path))
    seed, found = values(40)
    for value in found:
        assert gate.check(frame.format(value)), (seed, value)


@pytest.mark.parametrize("frame", FRAMES)
def test_value_introduced_as_a_credential_is_not_remembered(plugin, frame):
    seed, found = values(3)
    for value in found:
        plugin.remember(frame.format(value))
        plugin.remember(f"Keep the staging box tidy | why: {frame.format(value)}")
        assert not held(plugin, value), (seed, value)


@pytest.mark.parametrize("frame", FRAMES)
def test_value_introduced_as_a_credential_is_not_captured(plugin, frame):
    seed, found = values(3)
    for value in found:
        told = plugin.prompt(f"From now on: {frame.format(value)}") + plugin.stop()
        assert value.casefold() not in told.casefold(), (seed, value)
        assert not held(plugin, value), (seed, value)


def test_common_words_are_real_words():
    ordinary = set(pathlib.Path("solution/precedent/ordinary_words.txt").read_text().split())
    assert len(set(COMMON) & ordinary) > 10
