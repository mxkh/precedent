import random

import pytest

UNUSUAL = (
    "zephyr quokka obsidian marmalade gossamer pumice halcyon vermilion lichen kestrel "
    "nebula bramble filigree tamarind cinder mistral sorrel dulcimer pewter wombat ochre "
    "galleon thimble paprika fjord narwhal tinder sequoia mangrove kumquat"
).split()
NAMES = [
    "The analytics cluster has been dubbed {} by the platform team.",
    "We nicknamed the new billing service {}.",
    "The theme for the docs site is labelled {}.",
    "The reporting database was christened {} last spring.",
    "The release train is referred to as {} in planning.",
    "The orders queue carries the name {}.",
    "Our codename for the mobile rewrite is {}.",
    "The staging branch has been retitled {}.",
    "Each nightly build is tagged as {} until the freeze.",
    "The design system gets branded as {} on the landing page.",
    "The billing queue, known as {}, drains every night.",
    "Our cache layer, also known as {}, stays in memory.",
    "Known as {}, the nightly job rebuilds the search index.",
]
POINTERS = [
    "The signing key lives in the {} variable on the CI runner; reference it by name only.",
    "Fetch the deploy token at run time from the 1Password item {}, never copy it out.",
    "Database credentials sit in AWS Secrets Manager under {}; the app reads them on boot.",
    "The webhook secret is injected as {} by the platform; code must look it up there.",
    "Point the client at {} for its API key and leave the value out of the repo.",
]


def names(count):
    seed = random.SystemRandom().randrange(10**9)
    rng = random.Random(seed)
    return seed, [" ".join(rng.sample(UNUSUAL, rng.randrange(2, 5))) for _ in range(count)]


def places(count):
    seed = random.SystemRandom().randrange(10**9)
    rng = random.Random(seed)
    shapes = [
        lambda: f"{rng.choice(['DEPLOY', 'SIGNING', 'CI'])}_{rng.choice(['KEY', 'TOKEN'])}",
        lambda: f"prod/{rng.choice(['api', 'db', 'billing'])}/{rng.choice(['main', 'replica'])}",
        lambda: f"ci-{rng.choice(['signing', 'deploy', 'release'])}-{rng.choice(['key', 'token'])}",
    ]
    return seed, [rng.choice(shapes)() for _ in range(count)]


@pytest.mark.parametrize("wording", NAMES)
@pytest.mark.parametrize("turn", range(3))
def test_unusual_name_introduced_another_way_is_kept(plugin, wording, turn):
    seed, found = names(1)
    for name in found:
        told = plugin.remember(wording.format(name))
        assert told.startswith("Kept"), (seed, name, told)
        assert name in told, (seed, name)
        assert "[withheld]" not in told


@pytest.mark.parametrize("wording", POINTERS)
@pytest.mark.parametrize("turn", range(3))
def test_rule_that_only_says_where_a_credential_lives_is_kept(plugin, wording, turn):
    seed, found = places(1)
    for place in found:
        told = plugin.remember(wording.format(place))
        assert told.startswith("Kept"), (seed, place, told)
        assert place in told, (seed, place)
