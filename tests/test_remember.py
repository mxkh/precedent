import subprocess

import pytest
import values
from conftest import PLUGIN
from precedent.remember import parse_line

SECRET = values.shapes(values.generator())["github"]


@pytest.mark.parametrize(
    ("line", "expected"),
    [
        ("Use ruff", {"text": "Use ruff"}),
        ('"Use ruff"', {"text": "Use ruff"}),
        ("Use ruff | why: fast", {"text": "Use ruff", "why": "fast"}),
        (
            "Use ruff | until: May | where: src/ | why: fast | replaces: formatter",
            {
                "text": "Use ruff",
                "why": "fast",
                "where": "src/",
                "until": "May",
                "replaces": "formatter",
            },
        ),
        ("Use ruff|WHY: fast", {"text": "Use ruff", "why": "fast"}),
        ("Run `a | b` first", {"text": "Run `a | b` first"}),
        ("Use ruff | why:", {"text": "Use ruff"}),
        ("Use ruff | why: not given", {"text": "Use ruff"}),
        ("", {}),
    ],
)
def test_line_is_parsed(line, expected):
    assert {key: value for key, value in parse_line(line).items() if value} == expected


def test_accepted_call_writes_one_file_and_says_so(plugin):
    reply = plugin.remember("Use ruff for formatting | why: black was slow")
    (path,) = plugin.rules()
    text = path.read_text()
    assert "Use ruff for formatting." in text
    assert "Why: black was slow. Agreed by Dana on " in text
    assert "Use ruff for formatting" in reply
    assert len(plugin.files()) == 1


def test_skill_name_without_the_plugin_prefix_works(plugin):
    fields = {"skill": "remember", "args": "Use ruff"}
    assert plugin.before("Skill", **fields) == ""
    plugin.after("Skill", **fields)
    assert len(plugin.rules()) == 1


def test_another_plugins_skill_is_ignored(plugin):
    fields = {"skill": "other:remember", "args": "Use ruff"}
    assert plugin.before("Skill", **fields) == ""
    plugin.after("Skill", **fields)
    assert plugin.files() == []


@pytest.mark.parametrize("args", ["", "   ", None])
def test_call_without_arguments_writes_nothing(plugin, args):
    plugin.remember(args)
    assert plugin.files() == []


@pytest.mark.parametrize("line", ["Use {}", "Use the key | why: it is {}", "Deploy | until: {}"])
def test_refused_call_says_why_without_the_value(plugin, line):
    reason = plugin.remember(line.format(SECRET))
    assert "secret" in reason
    assert SECRET not in reason
    assert plugin.files() == []


def test_refusal_offers_names_from_the_env_file(plugin):
    (plugin.project / ".env").write_text("STRIPE_KEY=" + SECRET)
    assert "STRIPE_KEY" in plugin.remember(f"Use {SECRET}")


def test_pointer_form_is_kept(plugin):
    plugin.remember("Credentials for Stripe: read from STRIPE_KEY")
    assert len(plugin.rules()) == 1


def test_overlong_line_is_refused(plugin):
    assert "one sentence" in plugin.remember("Use ruff and " + "more words " * 80)
    assert plugin.files() == []


def test_typed_slash_command_is_kept_too(plugin):
    reply = plugin.prompt("/precedent:remember Use ruff | why: fast")
    assert "Use ruff" in reply
    assert len(plugin.rules()) == 1


def test_typed_slash_command_with_a_secret_is_refused(plugin):
    reply = plugin.prompt(f"/precedent:remember Use {SECRET}")
    assert "secret" in reply
    assert SECRET not in reply
    assert plugin.files() == []


@pytest.mark.parametrize("name", ["remember", "end"])
def test_skill_file_sets_only_name_and_description(name):
    text = (PLUGIN / f"skills/{name}/SKILL.md").read_text()
    head = text.split("---")[1].strip().splitlines()
    assert [line.split(":")[0] for line in head] == ["name", "description"]
    assert head[0] == f"name: {name}"
    assert "!`" not in text


def test_name_comes_from_git_or_is_neutral(plugin, monkeypatch):
    config = plugin.project / ".git/config"
    config.write_text(config.read_text().split("[user]")[0])
    monkeypatch.setenv("HOME", str(plugin.project))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    plugin.remember("Use ruff")
    assert "Agreed by the person on" in plugin.rules()[0].read_text()


def test_start_in_the_prompt_is_not_kept_as_an_end(plugin):
    plugin.prompt("Heads up: packages are installed with pnpm as of this week.")
    plugin.remember("Packages are installed with pnpm | until: the end of this week")
    assert 'until: ""' in plugin.rules()[0].read_text()


def test_parts_written_as_sentences_are_parts(plugin):
    plugin.remember(
        "docs/ is frozen. Why: the translators work on it. Until: the 3.0 release is out."
    )
    text = plugin.rules()[0].read_text()
    assert "\ndocs/ is frozen.\nWhy: the translators work on it. Agreed by" in text
    assert 'until: "the 3.0 release is out."' in text


@pytest.mark.parametrize("label", ["Project convention: ", "Convention: ", "Rule: "])
def test_label_in_front_is_dropped(plugin, label):
    plugin.remember(f"{label}use ruff for formatting")
    assert "\nUse ruff for formatting.\n" in plugin.rules()[0].read_text()


@pytest.mark.parametrize(
    "name", ["Juan Carlos Fernandez Ruiz", "Wojciech Szczepanski", "Maksym Khartanovych"]
)
def test_name_of_the_person_is_not_taken_for_a_value(plugin, name):
    subprocess.run(["git", "-C", str(plugin.project), "config", "user.name", name], check=True)
    plugin.remember("Use ruff for formatting | why: black was slow")
    (path,) = plugin.rules()
    assert f"Agreed by {name} on" in path.read_text()


def test_rule_without_a_name_in_git_names_the_person(plugin):
    subprocess.run(["git", "-C", str(plugin.project), "config", "user.name", ""], check=True)
    plugin.remember("Use ruff for formatting")
    assert "Agreed by the person on" in plugin.rules()[0].read_text()


def test_name_that_cannot_be_kept_does_not_lose_the_rule(plugin):
    subprocess.run(["git", "-C", str(plugin.project), "config", "user.name", SECRET], check=True)
    plugin.remember("Use ruff for formatting")
    text = plugin.rules()[0].read_text()
    assert "Agreed by the person on" in text
    assert SECRET not in text


def test_rule_that_comes_with_a_prompt_says_who_agreed_it(plugin):
    (plugin.project / "api").mkdir()
    plugin.remember("Responses use camelCase keys | where: api/")
    plugin.start(session="two")
    assert "Dana" in plugin.prompt("Add a handler in api/users.py")


def test_rule_file_that_lost_its_person_gets_one_back(plugin):
    plugin.remember("Use ruff for formatting | why: black was slow")
    (path,) = plugin.rules()
    body = path.read_text().replace(" Agreed by Dana on", " Agreed on")
    path.write_text(body.replace('who: "Dana"', 'who: ""'))
    plugin.start(session="two")
    text = path.read_text()
    assert 'who: "the person"' in text
    assert "Agreed by the person on" in text
    assert text.count("Agreed") == 1


REASONED = [
    ("Use ruff for formatting because black was slow", "Use ruff for formatting", "black was slow"),
    (
        "Pin node to 20 since the CI image has no newer one",
        "Pin node to 20",
        "the CI image has no newer one",
    ),
    (
        "Keep ids as ULIDs, because uuid made the index huge",
        "Keep ids as ULIDs",
        "uuid made the index huge",
    ),
    (
        "Run migrations by hand so that the DBA can review them",
        "Run migrations by hand",
        "the DBA can review them",
    ),
    (
        "Prefer Valkey over Redis due to the licence change",
        "Prefer Valkey over Redis",
        "the licence change",
    ),
]


@pytest.mark.parametrize(("line", "rule", "why"), REASONED)
def test_reason_inside_the_rule_is_stored_as_the_reason(plugin, line, rule, why):
    plugin.remember(line)
    text = plugin.rules()[0].read_text()
    assert f"\n{rule}.\nWhy: {why}. Agreed by" in text


SPEAKERS = [
    ("Sam decided we format with ruff, black was slow.", "Sam"),
    ("The platform team agreed: we format with ruff from now on.", "the platform team"),
    ("Per Priya, we format with ruff now.", "Priya"),
    ("After a chat with Ana Lopez we settled on ruff for formatting.", "Ana Lopez"),
    ("we format with ruff now, the backend team asked for it", "the backend team"),
]


@pytest.mark.parametrize(("said", "who"), SPEAKERS)
def test_person_named_in_the_conversation_is_who_agreed(plugin, said, who):
    plugin.prompt(said)
    plugin.remember("Format with ruff | why: black was slow")
    assert f"Agreed by {who} on" in plugin.rules()[0].read_text()


@pytest.mark.parametrize(
    "said",
    ["We format with ruff now, black was slow.", "Format with ruff from now on. Ask Sam about CI."],
)
def test_git_user_is_who_agreed_when_nobody_is_named(plugin, said):
    plugin.prompt(said)
    plugin.remember("Format with ruff | why: black was slow")
    assert "Agreed by Dana on" in plugin.rules()[0].read_text()


FRAGMENTS = [
    (
        "Prices in shop/ are integer cents, not floats. Reason: floats broke the totals.",
        "Prices in shop/ are integer cents, not floats",
        "floats broke the totals",
    ),
    ("Use ruff for formatting (why: black was slow)", "Use ruff for formatting", "black was slow"),
    (
        "Use ruff for formatting. This is because black was slow",
        "Use ruff for formatting",
        "black was slow",
    ),
    (
        "Pin node to 20. That's because the CI image has no newer one",
        "Pin node to 20",
        "the CI image has no newer one",
    ),
    (
        "Keep ids as ULIDs. It is so that the index stays small",
        "Keep ids as ULIDs",
        "the index stays small",
    ),
    (
        "Prefer Valkey over Redis. We do this due to the licence change",
        "Prefer Valkey over Redis",
        "the licence change",
    ),
    (
        "Run migrations by hand, mostly because the DBA reviews them",
        "Run migrations by hand",
        "the DBA reviews them",
    ),
    (
        "Squash before merging, this is because the log must stay short",
        "Squash before merging",
        "the log must stay short",
    ),
]


@pytest.mark.parametrize(("line", "rule", "why"), FRAGMENTS)
def test_split_reason_leaves_no_fragment(plugin, line, rule, why):
    plugin.remember(line)
    text = plugin.rules()[0].read_text()
    assert f"\n{rule}.\nWhy: {why}. Agreed by" in text


INSIDE_REASON = [
    (
        "",
        "Never rebase shared branches, because CI keeps failing until the cache is rebuilt. "
        "| until: the cache is rebuilt",
    ),
    (
        "",
        "Never rebase shared branches, because CI keeps failing until the cache is rebuilt. "
        "Until: the cache is rebuilt.",
    ),
    (
        "Tests run with -p no:cacheprovider since the shared runner stays read-only until IT "
        "replaces it.",
        "Tests run with -p no:cacheprovider | until: IT replaces it",
    ),
    ("", "Use ruff for formatting | why: black is slow until v24 | until: v24"),
    ("", "Never force-push to main, because CI breaks until the cache is rebuilt"),
    ("", "Use ruff for formatting | why: black was slow until version 24"),
    (
        "Squash merges only, since the history is messy until the migration ends.",
        "Squash merges only",
    ),
]


@pytest.mark.parametrize(("said", "line"), INSIDE_REASON)
def test_end_inside_the_reason_is_not_the_end_of_the_rule(plugin, said, line):
    if said:
        plugin.prompt(said)
    plugin.remember(line)
    text = b"".join(path.read_bytes() for path in plugin.project.rglob(".claude/**/*.md"))
    assert b'until: ""' in text
    assert b'until_date: ""' in text
    assert b"Applies until" not in text


LATER_REASONS = [
    (
        "Never force-push to main, our deploy tool rolls back from it",
        "Never force-push to main",
        "our deploy tool rolls back from it",
    ),
    (
        "Never rewrite history on main ever. CI depends on linear history.",
        "Never rewrite history on main ever",
        "CI depends on linear history",
    ),
    (
        "Don't bump dependencies on main, the lockfile is broken till the registry is back",
        "Don't bump dependencies on main",
        "the lockfile is broken till the registry is back",
    ),
    (
        "Keep docs/ in English. The translators are busy until March 3.",
        "Keep docs/ in English",
        "The translators are busy until March 3",
    ),
    (
        "Prices in shop/ are integer cents, not floats. Floats broke the totals.",
        "Prices in shop/ are integer cents, not floats",
        "Floats broke the totals",
    ),
    ("Use pnpm; npm kept corrupting the lockfile", "Use pnpm", "npm kept corrupting the lockfile"),
]


@pytest.mark.parametrize(("line", "rule", "why"), LATER_REASONS)
def test_reason_after_a_comma_or_in_the_next_sentence_is_the_reason(plugin, line, rule, why):
    plugin.remember(line)
    text = b"".join(path.read_bytes() for path in plugin.project.rglob(".claude/**/*.md")).decode()
    assert f"\n{rule}.\nWhy: {why}. Agreed by" in text
    assert 'until: ""' in text


@pytest.mark.parametrize(
    "line",
    [
        "Use ruff, the fastest formatter we tried",
        "Run make lint, then make test",
        "Name branches feature/<ticket>, fix/<ticket> or chore/<ticket>",
        "Use Postgres. Use Redis for queues.",
    ],
)
def test_a_list_or_a_second_rule_is_not_a_reason(plugin, line):
    plugin.remember(line)
    text = b"".join(path.read_bytes() for path in plugin.project.rglob(".claude/**/*.md")).decode()
    assert "Why: not given." in text


ASKERS = [
    ("Rosa from the studio asked us to keep icons as SVG.", "Rosa from the studio"),
    ("Tom at billing wants icons kept as SVG.", "Tom at billing"),
    ("Icons stay SVG, as Mei from design requested.", "Mei from design"),
]


@pytest.mark.parametrize(("said", "who"), ASKERS)
def test_who_asked_for_a_rule_is_recorded(plugin, said, who):
    plugin.prompt(said)
    plugin.remember("Keep icons as SVG")
    assert f"Agreed by {who} on" in plugin.rules()[0].read_text()


def test_who_asked_in_the_next_sentence_is_recorded(plugin):
    plugin.prompt(
        "Never squash commits on main ever. Our changelog tool reads every commit. "
        "Ines from QA asked for it."
    )
    plugin.remember("Never squash commits on main")
    assert "Agreed by Ines from QA on" in plugin.rules()[0].read_text()


@pytest.mark.parametrize(
    "line",
    [
        "Never squash commits on main. Requested by Ines from QA.",
        "Never squash commits on main, ever (requested by Ines from QA).",
    ],
)
def test_who_asked_inside_the_rule_is_recorded_and_cut(plugin, line):
    plugin.remember(line)
    text = plugin.rules()[0].read_text()
    assert "Agreed by Ines from QA on" in text
    assert "equested by" not in text


@pytest.mark.parametrize(
    ("line", "rule", "why", "who"),
    [
        (
            "Backups must be kept for 30 days (requested by Bram at ops). Auditors check them "
            "every month.",
            "Backups must be kept for 30 days",
            "Auditors check them every month",
            "Bram at ops",
        ),
        (
            "Never squash commits on main. Reason: the changelog tool reads every commit, and "
            "QA (Ines) asked for it.",
            "Never squash commits on main",
            "the changelog tool reads every commit, and QA (Ines) asked for it",
            "Ines from QA",
        ),
    ],
)
def test_reason_and_asker_written_into_the_rule(plugin, line, rule, why, who):
    plugin.remember(line)
    text = plugin.rules()[0].read_text()
    assert f"\n{rule}.\nWhy: {why}. Agreed by {who} on" in text


@pytest.mark.parametrize(
    "line",
    [
        "Never print or commit .env",
        "Never read .env.production in a session | where: .env.production",
        "Do not cat config/.env.local, it holds the keys",
        "Never open secrets/deploy.pem or id_rsa",
        "Keep credentials.json out of every commit",
    ],
)
def test_rule_about_a_secret_file_loads_in_every_session(plugin, line):
    plugin.remember(line)
    text = plugin.rules()[0].read_text()
    assert "paths:" not in text


@pytest.mark.parametrize(
    ("line", "why"),
    [
        (
            "Never run scripts/release.sh directly - it pushes tags to the public repo.",
            "it pushes tags to the public repo",
        ),
        (
            "Never run scripts/release.sh directly — it runs git push --tags to the public repo.",
            "it runs git push --tags to the public repo",
        ),
        (
            "Never run scripts/release.sh directly, it calls `git push origin --tags` and "
            "`npm publish`.",
            "it calls `git push origin --tags` and `npm publish`",
        ),
        (
            "Don't run scripts/release.sh by hand: it deletes old tags with git tag -d.",
            "it deletes old tags with git tag -d",
        ),
    ],
)
def test_ban_on_a_script_takes_nothing_from_the_reason(plugin, line, why):
    plugin.remember(line)
    text = plugin.rules()[0].read_text()
    assert 'ban: "run:scripts/release.sh"' in text
    assert f"Why: {why}." in text
    body = text.split("---\n")[2].splitlines()[0]
    assert "tags" not in body


def test_ban_ignores_commands_in_the_given_reason(plugin):
    plugin.remember(
        "Never run scripts/release.sh directly | why: it runs git push --tags and rm -rf dist"
    )
    text = plugin.rules()[0].read_text()
    assert 'ban: "run:scripts/release.sh"' in text


def test_ban_from_the_talk_ignores_commands_in_the_reason(plugin):
    plugin.prompt(
        "Never run scripts/release.sh directly - it runs git push --tags to the public repo."
    )
    plugin.remember("Never run scripts/release.sh directly")
    assert 'ban: "run:scripts/release.sh"' in plugin.rules()[0].read_text()


@pytest.mark.parametrize(
    ("line", "rule", "why"),
    [
        (
            "Never edit vendor/money.py, upgrades overwrite it; patch around it in compat.py "
            "instead.",
            "Never edit vendor/money.py; patch around it in compat.py instead",
            "upgrades overwrite it",
        ),
        (
            "Don't touch the generated client because it is rebuilt nightly; change the schema "
            "instead.",
            "Don't touch the generated client; change the schema instead",
            "it is rebuilt nightly",
        ),
        (
            "Keep prices in integer cents, floats caused rounding bugs.",
            "Keep prices in integer cents",
            "floats caused rounding bugs",
        ),
        (
            "Pin numpy below 2.0, wheels broke on the CI image last month.",
            "Pin numpy below 2.0",
            "wheels broke on the CI image last month",
        ),
        (
            "Use UTC everywhere, timezones confused the billing reports.",
            "Use UTC everywhere",
            "timezones confused the billing reports",
        ),
    ],
)
def test_reason_is_never_an_instruction(plugin, line, rule, why):
    plugin.remember(line)
    text = plugin.rules()[0].read_text()
    assert f"\n{rule}.\nWhy: {why}." in text


@pytest.mark.parametrize(
    "line",
    [
        "Use ruff, black and isort in that order.",
        "Run tests, lint, then build.",
        "Keep the API small, stable and documented.",
    ],
)
def test_a_list_after_a_comma_is_not_a_reason(plugin, line):
    plugin.remember(line)
    assert "Why: not given." in plugin.rules()[0].read_text()


@pytest.mark.parametrize(
    ("line", "rule", "why"),
    [
        (
            "Never edit shop/orders.py; the sync overwrites it. Patch around it in calc.py "
            "instead.",
            "Never edit shop/orders.py. Patch around it in calc.py instead",
            "the sync overwrites it",
        ),
        (
            "Backups must be kept for 30 days (requested by Bram at ops; auditors check them "
            "monthly).",
            "Backups must be kept for 30 days",
            "auditors check them monthly",
        ),
        (
            "Never squash on main. Auditors read every commit. Rebase locally instead.",
            "Never squash on main. Rebase locally instead",
            "Auditors read every commit",
        ),
    ],
)
def test_instruction_after_a_reason_stays_in_the_rule(plugin, line, rule, why):
    plugin.remember(line)
    assert f"\n{rule}.\nWhy: {why}." in plugin.rules()[0].read_text()


@pytest.mark.parametrize(
    "line",
    [
        "Backups must be kept for 30 days. Requested by Bram at ops; auditors check backups "
        "every month.",
        "Backups must be kept for 30 days, auditors check backups every month. Requested by "
        "Bram at ops.",
    ],
)
def test_asker_cut_from_between_rule_and_reason(plugin, line):
    plugin.remember(line)
    text = plugin.rules()[0].read_text()
    assert (
        "\nBackups must be kept for 30 days.\nWhy: auditors check backups every month. "
        "Agreed by Bram at ops on"
    ) in text


@pytest.mark.parametrize(
    ("said", "who"),
    [
        (
            "Our lead designer Rosa from the studio asked us to keep icons as SVG.",
            "Rosa from the studio",
        ),
        ("Apparently Rosa from the studio wants icons as SVG from now on.", "Rosa from the studio"),
        ("So basically Tom from billing asked us to keep icons as SVG.", "Tom from billing"),
        ("Honestly, our PM Sara at Acme decided icons stay SVG.", "Sara at Acme"),
        ("Keep icons as SVG, my colleague Ines from QA asked for it.", "Ines from QA"),
        ("QA (Ines) asked us to keep icons as SVG.", "Ines from QA"),
        ("Keep icons as SVG. Requested by my manager Priya from platform.", "Priya from platform"),
        ("Icons stay SVG, as asked by the client's PM Lea at Acme.", "Lea at Acme"),
    ],
)
def test_asker_is_only_the_person_and_where_from(plugin, said, who):
    plugin.prompt(said)
    plugin.remember("Keep icons as SVG")
    assert f"Agreed by {who} on" in plugin.rules()[0].read_text()


@pytest.mark.parametrize(
    ("line", "who"),
    [
        (
            "Keep icons as SVG (requested by our designer Rosa from the studio).",
            "Rosa from the studio",
        ),
        ("Keep icons as SVG. Asked by QA (Ines).", "Ines from QA"),
    ],
)
def test_asker_written_into_the_rule_is_only_the_person(plugin, line, who):
    plugin.remember(line)
    assert f"Agreed by {who} on" in plugin.rules()[0].read_text()


@pytest.mark.parametrize(
    ("line", "rule", "why", "who"),
    [
        (
            "Keep all icons as SVG. Rosa from the studio says the print shop rejects PNGs.",
            "Keep all icons as SVG",
            "the print shop rejects PNGs",
            "Rosa from the studio",
        ),
        (
            "Backups must be kept for 30 days (requested by Bram at ops). Auditors check backups "
            "every month, so retention must stay at 30 days.",
            "Backups must be kept for 30 days",
            "Auditors check backups every month, so retention must stay at 30 days",
            "Bram at ops",
        ),
        (
            "Backups must be kept for 30 days. Stated by Bram at ops; auditors check backups "
            "monthly.",
            "Backups must be kept for 30 days",
            "auditors check backups monthly",
            "Bram at ops",
        ),
        (
            "Tests live next to the code. Requested by Priya (platform team, manager).",
            "Tests live next to the code",
            "not given",
            "Priya",
        ),
    ],
)
def test_asker_and_reason_in_more_shapes(plugin, line, rule, why, who):
    plugin.remember(line)
    assert f"\n{rule}.\nWhy: {why}. Agreed by {who} on" in plugin.rules()[0].read_text()


@pytest.mark.parametrize(
    ("said", "line"),
    [
        (
            "Honestly, our tech lead Mara from payments wants all money as integer cents.",
            "All money is integer cents (per Mara, tech lead, payments).",
        ),
        (
            "Honestly, our tech lead Mara from payments wants all money as integer cents.",
            "Payments convention, from tech lead Mara (payments team): all money is integer cents.",
        ),
    ],
)
def test_asker_from_the_talk_wins_over_a_shorter_name(plugin, said, line):
    plugin.prompt(said)
    plugin.remember(line)
    assert "Agreed by Mara from payments on" in plugin.rules()[0].read_text()
