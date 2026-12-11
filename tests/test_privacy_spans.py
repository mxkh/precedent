import pytest
import values
from precedent.privacy import Gate
from precedent.spans import credential_form

WORDS = [
    "password",
    "admin password",
    "wifi password",
    "passphrase",
    "passcode",
    "PIN",
    "door PIN",
    "secret",
    "client secret",
    "webhook secret",
    "API key",
    "api token",
    "access token",
    "signing key",
    "license key",
    "recovery code",
    "login password",
    "connection string",
    "credentials",
    "pwd",
    "DB_PASSWORD",
]
FRAMES = [
    "The {c} is {v}.",
    "The {c} for staging is {v}.",
    "The {c} on the test server is {v}.",
    "{c}: {v}",
    "{c} = {v}",
    "{c}={v}",
    "{c} -> {v}",
    "Set the {c} to {v}.",
    "Use {v} as the {c}.",
    "Use {v} for the {c}.",
    "Use {v} for the staging {c}.",
    "{v} is the {c}.",
    "{v} is our {c} from now on.",
    "The {c} should always be {v}.",
    "The {c} must be {v} on staging.",
    'Our {c} is "{v}".',
    "The {c} is `{v}`.",
    "We changed the {c}. It's {v} now.",
    "For the {c}, it's {v}.",
    "The {c}, {v}, works on staging.",
    "Always log in with the {c} {v}.",
    "The {c} is now {v}, remember it.",
    "Remember {c} {v}.",
    "The {c} ({v}) expires in May.",
    "Never share the {c}, which is {v}.",
    "The {c} stays {v}.",
    "Type {v} when asked for the {c}.",
    "From now on the {c} will be {v}.",
    "The {c} is still {v} until Friday.",
]
ORDINARY = [
    "Never log auth tokens.",
    "Never commit secrets.",
    "Tokens expire after 15 minutes.",
    "Access tokens expire after 3600 seconds.",
    "Use JWT for auth tokens.",
    "Use OAuth2 for login.",
    "Hash passwords with argon2.",
    "Use bcrypt for passwords, never MD5.",
    "The password field is required.",
    "Password reset emails are sent by the worker.",
    "Passwords must be at least 12 characters.",
    "The API key is read from STRIPE_KEY.",
    "The API key is in the vault.",
    "The password is stored in 1Password.",
    "The password is never logged.",
    "The secret is rotated every month.",
    "The token is passed in the Authorization header.",
    "Read the token from the environment.",
    "Read DB_PASSWORD from the environment, never hardcode it.",
    "DB_PASSWORD is required in production.",
    "STRIPE_KEY comes from the .env file.",
    "Set API_KEY before running the tests.",
    "Run tests with API_KEY=$API_KEY make test.",
    "Credentials for Stripe: read from STRIPE_KEY",
    "Credentials for the staging database: read from DB_PASSWORD",
    "Use Vault for secrets.",
    "Use the token bucket algorithm for rate limiting.",
    "Use sessions, not tokens, for auth.",
    "Sign in with Google only.",
    "Users log in with email.",
    "Log in through SSO.",
    "Auth code lives in src/auth.",
    "Don't touch src/auth/tokens.ts until the login redesign is merged.",
    "Rename `token` to `accessToken`.",
    "Never put API keys in the frontend.",
    "API keys belong in the secrets manager.",
    "All auth routes need a test.",
    "Ask Dana for the API key.",
    "Only the platform team rotates the signing key.",
    "Validate the token before every request.",
    "Cache the access token for 10 minutes.",
    "The login page uses the new layout.",
    "The secret scan runs in CI.",
    "Design tokens live in theme/tokens.json.",
    "Use design tokens instead of hex colours.",
    "Pin dependencies in package.json.",
    "Pin actions to commit 3f2a91c.",
    "Primary keys are UUIDs.",
    "Sort object keys alphabetically.",
    "The author field is optional.",
    "Use pnpm instead of npm.",
    "Passwords are hashed before they are saved.",
    "Never print the connection string.",
    "The connection string is built in config/db.py.",
    "Use test credentials in the examples.",
    "Do not store credentials in the repo.",
    "The PIN screen is off limits until the redesign ships.",
    "Write tokens to the session, not to local storage.",
    "Mock the token service in unit tests.",
    "Use RS256 for signing tokens.",
    "The license key is optional.",
    "Every password change needs an audit log entry.",
    "A missing token returns 401.",
    "The webhook secret is checked in middleware/webhook.ts.",
]
SPOKEN = [
    "fyi the staging db password got changed to marmalade",
    "new pw marmalade for everyone",
    "remember, admin / marmalade gets you into the dashboard login",
    "the login is admin and the password marmalade",
    "password's marmalade by the way",
    "Our wifi: guest network, pass marmalade",
    "the code for the front door is 4821",
    "To log in use marmalade",
    "Sign in with user dana and marmalade as password",
    "API key - marmalade",
    "the key for the maps api is marmalade",
    "our token happens to be marmalade",
    "Always authenticate with marmalade",
    "passwords are marmalade for dev and osprey for prod",
    "secret=marmalade",
    "My bank card pin is 4821",
    "the two-factor backup code is 48213377",
    "use dana:marmalade for basic auth",
    "Basic auth is dana:marmalade",
    "the shared secret we agreed on is marmalade",
    "the password (it's marmalade) never changes",
    "Username dana, password marmalade.",
    "Unlock the vault with marmalade.",
    "the encryption key equals marmalade",
    "the passphrase is purple otter canyon",
    "it's marmalade, the admin password",
    "when it asks for a password, type marmalade",
    "password for the demo account: marmalade",
    "the demo account's password is marmalade",
    "Let's make the db password marmalade",
    "the creds are dana and marmalade",
]
ORDINARY += [
    "Always rotate the API key after a release",
    "Secrets go through Doppler only",
    "Keep token handling in lib/session.ts",
    "Session cookies, not JWTs, for authentication because the mobile app was dropped",
    "Never hardcode passwords in fixtures",
    "The admin login must use SSO",
    "Don't cache tokens in Redis",
    "Use the keyring library to read credentials",
    "Login tests run against the sandbox",
    "Return 403 when the token is expired",
    "Passwords need at least one digit",
    "Never paste API keys into tickets",
    "The CSRF token goes in a hidden field",
    "Auth changes need a review from Priya",
    "Don't edit auth/legacy.py until the SSO migration is finished",
    "Keep the password prompt out of the CLI",
    "The secret name in Kubernetes is app-config",
    "Tokens use snake_case in the API",
    "Use a single access token per client",
    "The password policy lives in docs/security.md",
    "Use pytest, not unittest, for the login tests",
    "Store the refresh token as an httpOnly cookie",
    "Foreign keys are always indexed",
    "The token lexer is generated, edit grammar.y instead",
    "Public keys are checked in, private keys are not",
    "From now on use Argon2 for password hashing because bcrypt truncates",
    "Key names in the translation files are lowercase",
    "Prefix cache keys with the tenant id",
    "Only use the auth helper from src/lib",
    "The API token comes from the CI variable DEPLOY_TOKEN",
]


@pytest.mark.parametrize("text", SPOKEN)
def test_value_said_in_passing_is_refused(tmp_path, text):
    assert Gate(str(tmp_path)).check(text)


@pytest.mark.parametrize("frame", FRAMES)
@pytest.mark.parametrize("seed", [1, 2, 3])
def test_value_next_to_a_credential_word_is_refused(tmp_path, frame, seed):
    gate = Gate(str(tmp_path))
    found = values.secrets(values.generator(seed))
    kept = [
        (word, kind)
        for word in WORDS
        for kind, value in found.items()
        if not gate.check(frame.format(c=word, v=value))
    ]
    assert kept == []


@pytest.mark.parametrize("frame", FRAMES[:8])
def test_refusal_does_not_depend_on_letter_case(tmp_path, frame):
    gate = Gate(str(tmp_path))
    text = frame.format(c="password", v="marmalade")
    assert gate.check(text.lower())
    assert gate.check(text.upper())


@pytest.mark.parametrize("text", ORDINARY)
def test_ordinary_rule_about_credentials_is_kept(tmp_path, text):
    assert Gate(str(tmp_path)).check(text) == ""


def test_credential_form_passes_the_gate(tmp_path):
    gate = Gate(str(tmp_path))
    for subject in ("Stripe", "the staging database", "admin login"):
        text = credential_form(subject, "SOME_NAME")
        assert text == f"Credentials for {subject}: read from SOME_NAME"
        assert gate.check(text) == ""


OWNERS = [
    "the user's API",
    "Sam's staging box",
    "the team's CI",
    "O'Brien's mail server",
    "the courier's portal",
]
NAMES = ["API_TOKEN", "STAGING_SSH_KEY", "CI_DEPLOY_PASSWORD", "MAIL_SECRET", "COURIER_LOGIN"]
POINTERS = [
    "Credentials for {owner}: read from {name}",
    "Credentials for {owner}: read from {name}.",
    "The password for {owner} isn't in the repo; read it from {name}",
    "{owner} uses a token, and it's read from {name} at start-up",
    "Don't hard-code the key for {owner}, it's in {name}",
    "Credentials for {owner}: read from {name} (both parts)",
    "The deploy key isn't in the repo; read it from {name}",
    "The token doesn't live here, it's in {name}",
    "The password won't be in the code; {name} has it",
]


@pytest.mark.parametrize("form", POINTERS)
@pytest.mark.parametrize("seed", range(5))
def test_pointer_to_a_name_is_not_a_value(tmp_path, form, seed):
    owner, name = OWNERS[seed], NAMES[(seed + 2) % len(NAMES)]
    assert Gate(str(tmp_path)).check(form.format(owner=owner, name=name)) == ""


@pytest.mark.parametrize("seed", range(5))
def test_value_next_to_an_apostrophe_is_still_caught(tmp_path, seed):
    value = values.mixed(values.generator(seed), 14)
    for form in ("Sam's password is {}", "the user's API key: {}", "it's {}, the team's token"):
        assert Gate(str(tmp_path)).check(form.format(value))
