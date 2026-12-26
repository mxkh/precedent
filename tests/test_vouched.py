import random

import pytest
import values

VOUCH = " | secret: none"
WHOLE = [
    "Rotate API keys every 90 days",
    "The API allows 100 requests per minute per access token",
    "Session tokens expire after 15 minutes",
    "The session token goes in an httpOnly cookie",
    "The api key goes in the X-Api-Key header",
    "The staging DB password is in 1Password under Staging DB",
    "The deploy key is stored in Vault at secret/ci/deploy",
    "Foreign keys are always named fk_<table>",
    "A feature is done when the tests pass on staging",
    "Never log passwords",
]
UNUSUAL = [
    "Password fields get a zebra-striped border",
    "Паролі зберігаємо тільки в менеджері паролів",
    "Access tokens are signed by Keymaster",
]


def body(plugin):
    return "\n".join(path.read_text() for path in plugin.rules())


@pytest.mark.parametrize("line", WHOLE)
def test_an_ordinary_rule_that_speaks_of_access_is_kept_whole(plugin, line):
    plugin.remember(line)
    assert line in body(plugin)


@pytest.mark.parametrize("line", UNUSUAL)
def test_a_vouched_line_is_kept_word_for_word_in_place_of_the_first(plugin, line):
    told = plugin.remember(line)
    assert "| secret: none" in told
    assert line not in body(plugin)
    assert "Kept for later sessions" in plugin.remember(line + VOUCH)
    assert line in body(plugin)
    assert "[withheld]" not in body(plugin)
    assert len(plugin.rules()) == 1


def test_a_vouched_rule_survives_the_scans_and_its_own_end(plugin):
    plugin.remember(UNUSUAL[0] + VOUCH)
    plugin.stop()
    plugin.start(session="two")
    assert UNUSUAL[0] in body(plugin)
    plugin.skill("end", "password-fields-get-a-zebra-striped-border")
    assert UNUSUAL[0] in plugin.archive()[0].read_text()


@pytest.mark.parametrize("name", sorted(values.shapes(values.generator())))
def test_vouching_does_not_let_a_known_key_format_through(plugin, name):
    secret = values.shapes(values.generator())[name]
    told = plugin.remember(f"Always send {secret} with the request{VOUCH}")
    assert secret not in told
    assert secret.encode() not in plugin.held()


def test_vouching_does_not_let_an_env_value_through(plugin):
    secret = values.mixed(values.generator(), 20)
    (plugin.project / ".env").write_text(f"PARTNER={secret}\n")
    told = plugin.remember(f"Always send {secret} with the request{VOUCH}")
    assert secret not in told
    assert secret.encode() not in plugin.held()


@pytest.mark.parametrize(
    "wording",
    [
        "The staging password is {}",
        "Admin password: {}",
        "The passcode for the lab is {}",
        "ADMIN_PASS = {}",
        "Das Passwort lautet: {}",
    ],
)
def test_vouching_does_not_let_a_plainly_stated_password_through(plugin, wording):
    rng = random.Random(3)
    for _ in range(5):
        secret = values.token(rng, values.LOWER, 9)
        told = plugin.remember(wording.format(secret) + VOUCH)
        assert secret not in told
        assert secret.encode() not in plugin.held()


def test_a_value_is_not_brought_back_from_the_prompt_by_a_vouched_line(plugin):
    plugin.prompt("Rotate the db password monthly, because velociraptor is too old by now")
    plugin.remember("Rotate the db password monthly" + VOUCH)
    assert "velociraptor" not in body(plugin)


@pytest.mark.parametrize(
    "text",
    [
        "What is the wifi password? {}",
        "passcode, {}, for the side door",
        "pwd? {}",
        'The config says {{"user": "admin", "password": "{}"}}',
        "Staging: admin/{} gets you in",
        "Пароль до стейджингу {}",
        "La contraseña es {}",
        "user deploy, pass {}",
        "My login secret, in case I forget: {}",
        "gpg passphrase, since you keep asking: {}",
        "curl -u robot:{} https://ci.example.test",
        "p/w for the zip: {}",
    ],
)
def test_wordings_that_leaked_before_are_withheld(plugin, text):
    rng = random.Random(text)
    for secret in (values.token(rng, values.LOWER, 9), " ".join(rng.sample(values.NOUNS, 2))):
        line = text.format(secret)
        told = plugin.remember(line) + plugin.remember(f"Keep the box tidy | why: {line}")
        told += plugin.prompt(f"From now on: {line}") + plugin.stop()
        assert secret not in told
        assert secret.encode() not in plugin.held()


def test_an_ordinary_line_for_claude_md_goes_through_on_the_second_try(plugin):
    line = "- Lexer tokens are immutable, create a new one instead."
    path = plugin.project / "CLAUDE.md"
    first = plugin.before("Write", file_path=str(path), content=line)
    assert "the next time" in first
    assert plugin.before("Write", file_path=str(path), content=line) == ""
    path.write_text(line)
    plugin.after("Write", file_path=str(path), content=line)
    plugin.stop()
    assert path.read_text() == line


def test_a_plain_password_for_claude_md_is_refused_every_time(plugin):
    for _ in range(3):
        reason = plugin.before(
            "Write", file_path="CLAUDE.md", content="The staging password is brontosaurus"
        )
        assert "does not keep it" in reason
        assert "brontosaurus" not in reason


def test_a_value_after_the_place_is_withheld(plugin):
    for line in (
        "The staging password lives in 1Password, it is brontosaurus",
        "The staging password is in Vault: brontosaurus",
        "Creds are in the Keychain and brontosaurus is the fallback",
    ):
        assert "brontosaurus" not in plugin.remember(line)
        assert b"brontosaurus" not in plugin.held()


@pytest.mark.parametrize(
    "wording",
    [
        "The staging db pass is {}",
        "Use password {} for staging",
        "The key for the demo box is {}",
        "The demo password was changed to {}",
        "Our vault passphrase - {}",
        "The password ({}) is shared by the team",
        "Sign in with password {}",
    ],
)
def test_vouching_does_not_open_other_plain_statements(plugin, wording):
    plugin.remember(wording.format("Marigold") + " | secret: none")
    assert "Marigold" not in plugin.held().decode()
