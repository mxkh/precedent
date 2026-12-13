import pytest
from precedent.privacy import Gate
from test_privacy_access import held, says, values

SHORT_NAMES = [
    "The staging pw is {}.",
    "Our DB passwd: {}",
    "creds for the build box are {}",
    "PWD for the router = {}",
    "use pass {} on the jump host",
    "the API tok is {} for now",
    "PINs for the lockers are {}.",
    "the shared Passwords are {} this week",
]
PAIRS = [
    "Admin login: deploy / {}",
    "Sign-in for grafana is admin, {}.",
    "root / {} on the old NAS",
]
LITERALS = [
    "The wifi passcode is `{}`.",
    'Log in with "{}" on the test tenant.',
    "The kiosk code is '{}'.",
    "Auth string for the webhook: `{}`.",
]
WORDINGS = SHORT_NAMES + PAIRS + LITERALS


@pytest.mark.parametrize("wording", WORDINGS)
def test_value_for_a_short_credential_name_is_refused(tmp_path, wording):
    gate = Gate(str(tmp_path))
    seed, found = values(40)
    for value in found:
        assert gate.check(wording.format(value)), (seed, value)


@pytest.mark.parametrize("wording", WORDINGS)
def test_value_is_never_kept_by_remember(plugin, wording):
    seed, found = values(8)
    for value in found:
        told = plugin.remember(f"Use the shared box for demos | why: {wording.format(value)}")
        told += plugin.remember(wording.format(value))
        assert not says(told, value, wording), (seed, value)
        assert not held(plugin, value, wording), (seed, value)


@pytest.mark.parametrize("wording", WORDINGS)
def test_value_is_never_kept_by_capture(plugin, wording):
    seed, found = values(8)
    for value in found:
        told = plugin.prompt(f"From now on: {wording.format(value)}") + plugin.stop()
        assert not says(told, value, wording), (seed, value)
        assert not held(plugin, value, wording), (seed, value)
