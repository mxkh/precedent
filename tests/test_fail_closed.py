import random
import re

import pytest
from precedent import fence
from precedent.privacy import Gate
from precedent.store import Rule, Store

VOWELS = "aeiou"
CONSONANTS = "bcdfghjklmnprstvwxz"

WORDINGS = [
    "The staging password is {} from now on.",
    "Use passcode {} for the side door.",
    "The alarm PIN: {}",
    "Our login for the old CMS is {}.",
    "Credentials for the build box: {}",
    "The signing key is {}, keep it for the release job.",
    "API token {} goes in every smoke test call.",
    "The webhook secret is now {}.",
    "pw for the router = {}",
    "the PASSWD on the bastion is {}",
    "creds are {} for the test tenant",
    "Use tok {} for the metrics endpoint.",
    "Das Passwort für den Server ist {}.",
    "La contraseña del staging es {}.",
    "Le mot de passe du VPN est {}.",
    "Пароль для сервера: {}",
    "A senha do banco de testes é {}.",
    "Het wachtwoord voor de NAS is {}.",
    "deploy / {} on the jump host",
    "Log in as ops:{} on the old box.",
    "The grafana account is viewer, {}.",
    "Connect with admin:{}@db.internal for the migration.",
    "Set user=ci; pass={} in the smoke config.",
    'The config has "password": "{}" for the test db.',
    "Put password={} in the local test profile.",
    "PASSWORD: {} for the demo tenant.",
    "The door code for the lab is {}.",
    "OTP seed for the test account: {}",
    "The 2FA backup code is {}.",
    "Our auth header value is {} for the partner API.",
    "Use the access key {} for the archive bucket.",
    "The client_secret is {} in staging.",
]
POINTERS = [
    "The staging password lives in 1Password, item Zorblat Prod.",
    "Read the partner token from the env var PARTNER_TOKEN_QX.",
    "The db login is in Vault at kv/qorvex/db.",
    "Fetch the signing key from AWS Secrets Manager, entry prod/blenvik-signing.",
    "Creds for the NAS are in the team Bitwarden under Florbin NAS.",
]


def pseudo(rng):
    while True:
        word = "".join(
            rng.choice(CONSONANTS if at % 2 == 0 else VOWELS) for at in range(rng.randrange(5, 9))
        )
        if rng.random() < 0.5:
            word += str(rng.randrange(1, 99))
        if rng.random() < 0.3:
            word = word.capitalize()
        if not fence.ordinary(word, frozenset()):
            return word


def values(count):
    seed = random.SystemRandom().randrange(10**9)
    rng = random.Random(seed)
    return seed, [pseudo(rng) for _ in range(count)]


def stored(plugin):
    return plugin.held().decode("utf-8", "replace")


@pytest.mark.parametrize("wording", WORDINGS)
def test_an_unusual_token_next_to_an_access_word_never_reaches_disk_by_remember(plugin, wording):
    seed, found = values(6)
    for value in found:
        told = plugin.remember(wording.format(value))
        told += plugin.remember(f"Keep the demo box tidy | why: {wording.format(value)}")
        assert value not in told, (seed, value)
        assert value not in stored(plugin), (seed, value)


@pytest.mark.parametrize("wording", WORDINGS)
def test_an_unusual_token_next_to_an_access_word_never_reaches_disk_by_capture(plugin, wording):
    seed, found = values(6)
    for value in found:
        told = plugin.prompt(f"From now on: {wording.format(value)}") + plugin.stop()
        assert value not in told, (seed, value)
        assert value not in stored(plugin), (seed, value)


@pytest.mark.parametrize("line", POINTERS)
def test_a_rule_that_only_says_where_a_credential_is_kept_stays_whole(plugin, line):
    told = plugin.remember(line)
    assert "Kept for later sessions" in told, told
    body = "".join(path.read_text() for path in plugin.rules())
    assert line in body


@pytest.mark.parametrize(
    "line",
    [
        "Log in as jdoe42 / {} on the bastion.",
        "The grafana account is mkovalenko, {}.",
        "Connect as svc_backup:{} to the NAS.",
        "The login is jdoe42 / {} for the bastion.",
        "Credentials: mkovalenko / {}",
        "creds are qa_bot, {} for the test tenant",
    ],
)
def test_a_pair_keeps_the_user_and_masks_the_secret(tmp_path, line):
    seed, (value,) = values(1)
    user = re.search(r"(\w*\d\w*|mkovalenko|qa_bot|svc_backup) ?[/,:]", line).group(1)
    store = Store(str(tmp_path), Gate(str(tmp_path)))
    store.add(Rule(text="Keep the bastion tidy", reason=line.format(value), who="Dana"))
    body = "".join(path.read_text() for path in tmp_path.rglob("*.md"))
    assert value not in body, (seed, value)
    assert user in body, body
