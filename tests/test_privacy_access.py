import pathlib
import random
import re

import pytest
from precedent import call, capture, remember, store, withhold
from precedent.privacy import Gate

ORDINARY = pathlib.Path("solution/precedent/ordinary_words.txt").read_text().split()
STRUCTURE = set(
    "a an the and or but if when then than to into onto in on at by for from with without "
    "of as is are was were be been it its this that these those you your we our us they "
    "them he she his her their my its every each some any ourselves yourself themselves "
    "people anyone anybody someone everyone nobody us them him me not no yes do does did "
    "so because since until unless while after before".split()
)
INSTRUCTIONS = withhold.CONFIRMING | withhold.KNOWN
LEFT_OUT = (
    STRUCTURE
    | INSTRUCTIONS
    | withhold.MARKING
    | withhold.DESCRIBING
    | withhold.FILLER
    | withhold.LINKS
    | {"how", "off", "what", "where", "which", "who"}
)
POOL = [
    word
    for word in ORDINARY
    if word.isalpha()
    and len(word) > 2
    and not re.fullmatch(r"[a-z]+(?:ed|en)", word)
    and word not in LEFT_OUT
]
ACCESS = [
    "When the bastion asks, type {}.",
    "At the prompt, enter {} and press return.",
    "Tell the guard at the loading dock {} to get through.",
    "If the bot challenges you, answer {}.",
    "Paste {} into the unlock box on the build server.",
    "{} opens the shared drive for the design team.",
    "The staging dashboard unlocks with {}.",
    "Sign in to the vendor portal using {}.",
    "Keep {} to yourself; it gets you into the billing console.",
    "Don't share {} with anyone outside the team.",
    "The private words for the vault are {}.",
    "Our wifi lets you on once you key in {}.",
    "Say {} to the voice gate to get into the lab.",
    "Respond with {} when the deploy tool asks who you are.",
    "{} is what you type to get past the admin screen.",
    "This stays between us: {} gets you into prod.",
    "Ask the on-call for access; the answer to the security question is {}.",
]
QUOTED = [
    'Deploy staging from main; the staging sign-in is the "{}" setup.',
    "Our VPN login uses the '{}' profile, so ask before changing it.",
    "Use the shared token called \u201c{}\u201d for the nightly job.",
]
IN_REASON = [
    "Use the base image from ECR, because the registry only lets us in with {}.",
    "Use the old CI runner, since {} is what it accepts at login.",
]
IN_END = [
    "Pin node 20 until someone types {} into the release prompt again.",
]
WORDINGS = ACCESS + QUOTED + IN_REASON + IN_END


def words_of(text):
    return set(re.findall(r"[a-z]+", text.casefold()))


OWN_WORDS = words_of(
    " ".join(
        text
        for module in (call, capture, remember, store)
        for text in vars(module).values()
        if isinstance(text, str) and " " in text
    )
)


def styled(rng, words):
    style = rng.choice(["lower", "title", "upper", "mixed"])
    if style == "title":
        return [word.title() for word in words]
    if style == "upper":
        return [word.upper() for word in words]
    if style == "mixed":
        return [rng.choice([word, word.title(), word.upper()]) for word in words]
    return words


def values(count, smallest=1):
    seed = random.SystemRandom().randrange(10**9)
    rng = random.Random(seed)
    found = [
        " ".join(styled(rng, rng.sample(POOL, rng.randrange(smallest, 6)))) for _ in range(count)
    ]
    return seed, found


def says(told, value, wording):
    if len(value.split()) > 1:
        return re.search(rf"(?<!\w){re.escape(value)}(?!\w)", told, re.IGNORECASE) is not None
    if value.casefold() in OWN_WORDS | words_of(wording):
        return False
    before, _, after = wording.partition("{}")
    pairs = [f"{before.split()[-1]} {value}" if before.split() else ""]
    pairs.append(f"{value} {after.split()[0]}" if after.split() else "")
    return any(
        pair and re.search(rf"(?<!\w){re.escape(pair)}(?!\w)", told, re.IGNORECASE)
        for pair in pairs
    )


def held(plugin, value, wording):
    kept = plugin.held().decode("utf-8", "replace")
    if len(value.split()) > 1:
        plain = [word.casefold() for word in value.split()]
        kept = kept.casefold()
        return any(f"{one} {two}" in kept for one, two in zip(plain, plain[1:], strict=False))
    return says(kept, value, wording)


@pytest.mark.parametrize("wording", WORDINGS)
def test_value_given_for_getting_in_is_refused(tmp_path, wording):
    gate = Gate(str(tmp_path))
    seed, found = values(60)
    for value in found:
        assert gate.check(wording.format(value)), (seed, value)


@pytest.mark.parametrize("wording", WORDINGS)
def test_value_given_for_getting_in_is_kept_as_a_placeholder(plugin, wording):
    seed, found = values(3)
    for value in found:
        told = plugin.remember(wording.format(value))
        assert not says(told, value, wording), (seed, value)
        assert not held(plugin, value, wording), (seed, value)
    kept = "\n".join(rule.read_text() for rule in plugin.rules())
    assert "[withheld]" in kept


@pytest.mark.parametrize("wording", ACCESS)
def test_value_in_the_reason_or_end_is_withheld(plugin, wording):
    seed, found = values(2, smallest=2)
    for value in found:
        plugin.remember(f"Keep the staging box tidy | why: {wording.format(value)}")
        plugin.remember(f"Use the old runner | until: {wording.format(value)}")
        assert not held(plugin, value, wording), (seed, value)


@pytest.mark.parametrize("wording", WORDINGS)
def test_value_given_for_getting_in_is_not_captured(plugin, wording):
    seed, found = values(3)
    for value in found:
        told = plugin.prompt(f"From now on: {wording.format(value)}") + plugin.stop()
        assert not says(told, value, wording), (seed, value)
        assert not held(plugin, value, wording), (seed, value)


@pytest.mark.parametrize(
    "line",
    [
        "Type `make test` before every commit.",
        "Answer in Ukrainian when the person writes in Ukrainian.",
        "Enter the repo folder before running scripts.",
        "Reply to review comments within a day.",
        "Paste the full stack trace into the issue.",
        "The deploy tool asks for confirmation, so type yes.",
        "Sign in to the vendor portal through SSO only.",
        "Keep the changelog to one line per change.",
    ],
)
def test_ordinary_rules_with_the_same_verbs_are_kept_whole(plugin, line):
    told = plugin.remember(line)
    assert told.startswith("Kept"), told
    assert "[withheld]" not in told
