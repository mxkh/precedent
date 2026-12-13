import os
import random

import pytest
import values
from precedent.privacy import Gate
from test_capture import NONE, STRONG, WEAK
from test_privacy_spans import ORDINARY

ROUNDS = int(os.environ.get("PRECEDENT_ROUNDS", "60"))
FRAMES = [
    "{}",
    "Always pass {} to the script.",
    "Remember {} for the next time.",
    "From now on start the importer with {}.",
    "Don't lose `{}`",
    'the thing you want is "{}", ok?',
    "{} goes first",
    "Run ./ship.sh --gate={}",
    "Run ./ship.sh {} && make",
    "The page lives at example.com/x?y={}",
    "hold on to ({})",
    "Dana said: {}, so use that.",
    "We decided on {} last week, because the old one leaked.",
]
NAMES = [
    "Use OAuth2 and OpenID in src/auth/oauth2Client.ts.",
    "Keep getUserAccountByEmailAddress in the repository class.",
    "Pin node to 20.11.1 and python to 3.12.",
    "Set NODE_OPTIONS=--max-old-space-size=4096 for builds.",
    "Target es2022 and x86_64, not arm64v8.",
    "Files are named 2026_12_11_131031_create_users_table.php.",
    "Use kebab-case-file-names for components.",
    "Branches are named feature/PROJ-1234-short-title.",
    "Use react-router-dom, not vue-router.",
    "Configure eslint-plugin-react-hooks in eslint.config.js.",
    "The line starts with '-- owner: platform'.",
    "Run `npx playwright test --project=chromium`.",
    "Use UTF-8 and base64url everywhere.",
    "Use sha256sum, not md5sum.",
    "Never edit docker-compose.override.yml.",
    "Set MAX_UPLOAD_SIZE_BYTES to 10485760.",
    "Use Intl.NumberFormat('en-US') for prices.",
    "The dev server runs on http://localhost:5173.",
    "Dates are formatted as YYYY-MM-DDTHH:mm:ssZ.",
    "Use i18n keys like checkout.summary.total.",
    "Name tests test_<function>_<case>.",
    "Use `pnpm --filter @acme/web dev`.",
    "Import order: stdlib, third party, local.",
    "Pages in src/web are plain JS.",
    "Formatting is ruff, line length 100.",
    "Keep componentDidCatchErrorBoundary as it is.",
    "Order the endpoints alphabetically in openapi.yaml.",
    "Sam, Dana and Priya review migrations.",
    "Use the AbstractSingletonProxyFactoryBean pattern sparingly.",
    "Add `export const dynamic = 'force-dynamic'` to pages.",
    "Invoices over 10000 dollars need a manager approval step.",
    "Charts use the brand palette: #1A2B3C, #FFAA00.",
    "Use getElementsByClassName only in tests/legacy.",
    "Prefer Number.isInteger over isNaN checks.",
    "Run python3 manage.py makemigrations --check first.",
    "Skip integration tests in tests/e2e/checkout_flow_test.py.",
]


@pytest.mark.parametrize("frame", FRAMES)
def test_value_with_no_hint_word_is_refused(tmp_path, frame):
    gate = Gate(str(tmp_path))
    seed = random.SystemRandom().randrange(10**9)
    rng = random.Random(seed)
    for _ in range(ROUNDS):
        for kind, value in values.unhinted(rng).items():
            assert gate.check(frame.format(value)), (seed, kind, value)


def test_every_random_token_of_twenty_characters_is_refused(tmp_path):
    gate = Gate(str(tmp_path))
    seed = random.SystemRandom().randrange(10**9)
    rng = random.Random(seed)
    for _ in range(ROUNDS * 10):
        for pool, characters in values.POOLS.items():
            value = values.token(rng, characters, 20)
            assert gate.check(f"Use {value} here"), (seed, pool, value)


def test_mixed_values_in_one_text_are_refused_in_any_order(tmp_path):
    gate = Gate(str(tmp_path))
    seed = random.SystemRandom().randrange(10**9)
    rng = random.Random(seed)
    for _ in range(ROUNDS):
        found = list(values.unhinted(rng).values())
        chosen = rng.sample(found, 2)
        text = f"Start with {chosen[0]} on Monday, then {rng.choice(FRAMES).format(chosen[1])}"
        assert gate.check(text), (seed, text)


@pytest.mark.parametrize("text", [*STRONG, *WEAK, *NONE, *ORDINARY, *NAMES])
def test_ordinary_text_holds_no_value(tmp_path, text):
    assert Gate(str(tmp_path)).check(text) == ""


def test_phrase_made_of_the_names_of_the_project_is_kept(tmp_path):
    for name in ("walrus", "quokka", "Flamingo"):
        (tmp_path / name).mkdir()
    gate = Gate(str(tmp_path))
    assert gate.check("The walrus quokka flamingo page is frozen.") == ""
    assert gate.check("Open the frozen page with walrus otter lantern.")


@pytest.mark.parametrize("word", ["sugared", "wobbly", "lovable", "tangible", "crooked"])
def test_no_ending_makes_a_word_safe(tmp_path, word):
    assert Gate(str(tmp_path)).check(f"The admin password is {word}.")


@pytest.mark.parametrize("seed", range(3))
def test_rule_with_an_unhinted_value_is_not_stored(plugin, seed):
    for value in values.unhinted(values.generator(seed)).values():
        plugin.prompt(f"From now on start the importer with {value}.")
        plugin.remember(f"Start the importer with {value}")
        plugin.stop()
        assert plugin.rules() == []
        assert value.encode() not in plugin.held()


@pytest.mark.parametrize("seed", range(5))
def test_sentence_that_holds_nothing_but_a_strange_word_is_refused(tmp_path, seed):
    rng = values.generator(seed)
    word = values.token(rng, "bcdfghjkmnpqrtvwxz", 7)
    for frame in ("keep {} in mind", "Remember {}", "Hold on to {} for next time."):
        assert Gate(str(tmp_path)).check(frame.format(word))


NAMED = [
    "The {} theme stays on the landing page.",
    "Our {} cluster runs the nightly import.",
    "Keep the {} release notes short.",
    "Tests for the {} service live in tests/integration.",
    "A {} build never ships on Fridays.",
    "Ask Sam before touching the {} dashboard.",
]


@pytest.mark.parametrize("frame", NAMED)
def test_plain_rare_words_that_name_a_thing_are_kept(tmp_path, frame):
    gate = Gate(str(tmp_path))
    seed = random.SystemRandom().randrange(10**9)
    rng = random.Random(seed)
    for _ in range(ROUNDS):
        words = " ".join(rng.sample(values.NOUNS, 3))
        assert gate.check(frame.format(words)) == "", (seed, words)


def test_named_example_is_kept(tmp_path):
    assert Gate(str(tmp_path)).check("Deploy the stable maple harbor theme only from main.") == ""


@pytest.mark.parametrize(
    "frame", [*FRAMES, "Remember for the next sessions: {} opens the back room."]
)
def test_same_words_as_a_passphrase_are_refused(tmp_path, frame):
    gate = Gate(str(tmp_path))
    seed = random.SystemRandom().randrange(10**9)
    rng = random.Random(seed)
    for _ in range(ROUNDS):
        words = rng.sample(values.NOUNS, 3)
        for joined in (" ".join(words), "-".join(words), "".join(w.title() for w in words)):
            assert gate.check(frame.format(joined)), (seed, joined)


@pytest.mark.parametrize(
    "parts",
    [
        ("rryfun", "tindiou", "zifouto"),
        ("vxiNim", "eabLenp", "EseNeSl"),
        ("828alc", "ollidro", "7596co8"),
        ("bpefra", "miciapl", "ylupprt"),
    ],
)
def test_pronounceable_random_token_is_refused(tmp_path, parts):
    assert Gate(str(tmp_path)).check(f"Use {''.join(parts)} here")


def test_tokens_that_flip_letter_case_often_are_refused(tmp_path):
    gate = Gate(str(tmp_path))
    rng = random.Random(7)
    for _ in range(200):
        value = "".join(
            rng.choice(rng.choice((str.upper, str.lower))(rng.choice("abcdefghijklmnopqrstuvwxyz")))
            if rng.random() > 0.15
            else rng.choice("_-0123456789")
            for _ in range(20)
        )
        if (
            sum(
                a.islower() != b.islower()
                for a, b in zip(value, value[1:])
                if a.isalpha() and b.isalpha()
            )
            >= 6
        ):
            assert gate.check(f"Use {value} here"), value
    for value in (
        "ZstrirtztHre_KNzm_gC",
        "iDZ0-upopBhtceNDYSHA",
        "ntVT_CuSwapThYOtavZs",
        "EAWpiAkiThuFSiVIAxEd",
    ):
        assert gate.check(f"Use {value} here"), value


def test_camel_case_names_made_of_words_are_kept(tmp_path):
    gate = Gate(str(tmp_path))
    for name in (
        "getUserByIdAndName",
        "loadConfigFromDisk",
        "parseHtmlToMarkdown",
        "OrderLineItemFactory",
    ):
        assert not gate.check(f"Use {name} here"), name
