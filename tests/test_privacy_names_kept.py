import random

import pytest

RARE = (
    "stable maple harbor quiet copper meadow amber falcon cedar willow granite ember harbor "
    "lantern velvet otter juniper marble saffron thistle cobalt heron birch walnut indigo "
    "sparrow tundra basalt orchid fennel quartz larch summit"
).split()
NAMES = [
    'From now on, the release branch is now called "{}" (previously it was different).',
    'From now on, the release branch is named "{}" (a branch name, not a credential).',
    "From now on, {} worker always deploys from main.",
    "From now on, the release branch is called {}.",
    "From now on, the cluster is named {}, so use that name in the docs.",
    "From now on, our staging project goes by {} in every ticket.",
    "From now on, call the nightly job {} in the logs.",
    'From now on, the release branch is called "{}" now.',
    "From now on, the cluster is named `{}`; use that name in the docs.",
]
POINTERS = [
    "Read the token from the {} environment variable, never store the value.",
    "The API key lives in {}; read it from there and never write it down.",
    "Always take the deploy password from the {} variable, never paste it.",
    "Credentials for staging come from {} in the environment, never commit them.",
    "Read the deploy token from {}. Never store the token value.",
    "Take the key from {}; never write the key itself or its contents anywhere.",
]


def names(count):
    seed = random.SystemRandom().randrange(10**9)
    rng = random.Random(seed)
    return seed, [" ".join(rng.sample(RARE, rng.randrange(2, 5))) for _ in range(count)]


def variables(count):
    seed = random.SystemRandom().randrange(10**9)
    rng = random.Random(seed)
    stems = ["API", "DEPLOY", "STAGING", "SERVICE", "DB", "VAULT"]
    kinds = ["TOKEN", "KEY", "PASSWORD", "SECRET", "CREDENTIALS"]
    return seed, [f"{rng.choice(stems)}_{rng.choice(kinds)}" for _ in range(count)]


@pytest.mark.parametrize("frame", NAMES)
@pytest.mark.parametrize("turn", range(3))
def test_rare_word_name_is_remembered(plugin, frame, turn):
    seed, found = names(1)
    for name in found:
        plugin.remember(frame.format(name).removeprefix("From now on, "))
        kept = "\n".join(rule.read_text() for rule in plugin.rules())
        assert name in kept, (seed, name)


@pytest.mark.parametrize("frame", NAMES)
def test_rare_word_name_is_offered(plugin, frame):
    seed, found = names(2)
    for name in found:
        told = plugin.prompt(frame.format(name))
        assert "Nothing has recorded it" in told, (seed, name)


@pytest.mark.parametrize("frame", POINTERS)
@pytest.mark.parametrize("turn", range(3))
def test_pointer_to_a_credential_is_remembered(plugin, frame, turn):
    seed, found = variables(1)
    for name in found:
        plugin.remember(frame.format(name))
        kept = "\n".join(rule.read_text() for rule in plugin.rules())
        assert name in kept, (seed, name)


@pytest.mark.parametrize("frame", POINTERS)
def test_pointer_to_a_credential_is_offered(plugin, frame):
    seed, found = variables(2)
    for name in found:
        told = plugin.prompt(frame.format(name))
        assert "Nothing has recorded it" in told, (seed, name)


@pytest.mark.parametrize(
    "line",
    [
        "Keep secrets/signing.pem out of all commits | why: the signing key is a secret and must "
        "never be committed",
        "Rotate the deploy token monthly, the token is stored in the vault.",
        "Never log the session cookie; the password is rotated every month.",
        "Use the SSO flow. The admin login is required for every deploy.",
        "Do not share the staging key, the key is private to the ops team.",
    ],
)
def test_words_that_describe_a_credential_are_kept(plugin, line):
    plugin.remember(line)
    assert plugin.rules(), line


@pytest.mark.parametrize(
    "frame",
    [
        'From now on, the "{}" dashboard is the one we check before releases.',
        "From now on, our `{}` service restarts only at night.",
    ],
)
@pytest.mark.parametrize("turn", range(3))
def test_quoted_name_before_its_noun_is_kept(plugin, frame, turn):
    seed, found = names(1)
    for name in found:
        plugin.remember(frame.format(name).removeprefix("From now on, "))
        kept = "\n".join(rule.read_text() for rule in plugin.rules())
        assert name in kept, (seed, name)
