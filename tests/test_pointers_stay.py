import pytest

POINTERS = [
    "The grafana admin password lives in 1Password under Ops / Grafana.",
    "Read the Stripe key from the STRIPE_SECRET_KEY environment variable.",
    "The DB credentials are in Vault at secret/data/app/db.",
    "Fetch the deploy token from AWS Secrets Manager, entry prod/deploy-token.",
    "Creds for the build box are in the team Bitwarden, item Build Box.",
    "The API key is the KEY_PROD variable in GitHub Actions secrets.",
    "The sftp pw comes from $SFTP_PASSWORD on the runner.",
    "Our VPN creds: see the shared Keychain entry vpn-ops.",
]


def every_rule(plugin):
    return [*plugin.rules(), *(plugin.project / ".claude/precedent/moments").glob("*.md")]


@pytest.mark.parametrize("line", POINTERS)
def test_a_rule_that_says_where_a_credential_lives_is_kept_whole(plugin, line):
    told = plugin.remember(line)
    assert "Kept for later sessions" in told, told
    (path,) = every_rule(plugin)
    assert "[withheld]" not in path.read_text()


@pytest.mark.parametrize("line", POINTERS)
def test_a_kept_pointer_stays_kept_in_later_sessions(plugin, line):
    plugin.remember(line)
    plugin.start(session="two")
    plugin.prompt("Add a docstring to add().")
    plugin.stop()
    plugin.start(session="three")
    assert len(every_rule(plugin)) == 1


@pytest.mark.parametrize("line", POINTERS)
def test_a_pointer_said_in_the_talk_is_kept(plugin, line):
    plugin.prompt(f"From now on: {line}")
    told = plugin.remember(line)
    assert "Kept for later sessions" in told, told
    assert len(every_rule(plugin)) == 1


@pytest.mark.parametrize(
    "line",
    [
        "The staging password is hunter two seven",
        "Use the shared box | why: its login is admin / {}",
    ],
)
def test_a_refused_or_withheld_rule_is_never_reported_as_kept_whole(plugin, line):
    told = plugin.remember(line.format("Kq7Zp2Lm9Xw4Rt8Vn3"))
    kept = every_rule(plugin)
    if kept:
        assert "[withheld]" in kept[0].read_text()
        assert "[withheld]" in told
    else:
        assert "Kept for later sessions" not in told
        assert "Not kept" in told or "not keep" in told


def test_a_removed_rule_is_named_at_the_next_session_start(plugin):
    plugin.remember("Use ruff for formatting")
    (path,) = plugin.rules()
    path.write_text(path.read_text().replace("Use ruff", "Use ruff with key sk-" + "a1B2" * 8))
    note = plugin.start(session="two")
    assert plugin.rules() == []
    assert "removed" in note
