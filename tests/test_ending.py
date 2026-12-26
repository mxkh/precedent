import datetime
import re
import subprocess

import pytest
import values

TODAY = datetime.date.today()
YESTERDAY = (TODAY - datetime.timedelta(days=1)).isoformat()


@pytest.fixture
def auth(plugin):
    plugin.remember("Leave the auth module alone | until: the login redesign is merged")
    plugin.start(session="two")
    return plugin


def moments(plugin):
    return sorted((plugin.project / ".claude/precedent/moments").glob("*.md"))


def date_rule(plugin, date):
    plugin.remember("Skip the e2e tests | until: end of today")
    (path,) = moments(plugin)
    path.write_text(path.read_text().replace(TODAY.isoformat(), date))


def test_passed_date_ends_the_rule_and_says_so(plugin):
    date_rule(plugin, YESTERDAY)
    note = plugin.start(session="two")
    assert "e2e tests" in note
    assert "Skip the e2e tests" not in note
    assert "ended" in note
    assert moments(plugin) == []
    (path,) = plugin.archive()
    assert 'ended_because: "its date passed"' in path.read_text()
    assert len(note) <= 800


def test_it_is_announced_once(plugin):
    date_rule(plugin, YESTERDAY)
    plugin.start(session="two")
    assert plugin.start(session="three") == ""


def test_date_that_is_today_has_not_passed(plugin):
    plugin.remember("Skip the e2e tests | until: end of today")
    assert plugin.start(session="two") == ""
    assert len(moments(plugin)) == 1


@pytest.mark.parametrize("date", ["", "soon", "2026-13-45"])
def test_unreadable_date_ends_nothing(plugin, date):
    date_rule(plugin, date)
    plugin.start(session="two")
    assert len(moments(plugin)) == 1


@pytest.mark.parametrize(
    "text",
    [
        "The login redesign is merged.",
        "ok the login redesign landed yesterday, fix the typo in auth",
        "Good news, we shipped the redesign of the login!",
        "login redesign is live now",
        "The redesign got merged, so carry on",
    ],
)
def test_reported_event_reaches_claude(auth, text):
    note = auth.prompt(text)
    assert "precedent:end" in note
    assert "leave-the-auth-module-alone" in note
    assert "login redesign" in note


@pytest.mark.parametrize(
    "text",
    [
        "Is the login redesign merged?",
        "The login redesign isn't merged yet.",
        "Once the login redesign is merged we'll see.",
        "The payment redesign doc is ready for review.",
        "I merged the docs branch.",
        "Work on the login redesign",
    ],
)
def test_other_prompts_do_not(auth, text):
    assert "precedent:end" not in auth.prompt(text)


@pytest.mark.parametrize(
    "text",
    [
        "You can touch the auth module again.",
        "Forget what I said about leaving auth alone.",
        "The rule about the auth module no longer applies.",
    ],
)
def test_person_lifting_the_rule_reaches_claude(auth, text):
    assert "precedent:end" in auth.prompt(text)


def test_unanswered_report_is_asked_about_once(auth):
    auth.prompt("The login redesign is merged.")
    assert "precedent:end" in auth.stop()
    assert auth.stop() == ""


def test_ended_rule_is_not_asked_about(auth):
    auth.prompt("The login redesign is merged.")
    auth.skill("end", "leave-the-auth-module-alone | why: the login redesign is merged")
    assert auth.stop() == ""


@pytest.mark.parametrize(
    "args",
    [
        "leave-the-auth-module-alone | why: the redesign is merged",
        "leave-the-auth-module-alone",
        "Leave the auth module alone | why: merged",
        "the auth module rule | why: merged",
    ],
)
def test_end_archives_the_rule(auth, args):
    reply = auth.skill("end", args)
    assert "no longer applies" in reply
    assert auth.rules() == []
    assert len(auth.archive()) == 1


def test_ending_an_unknown_rule_lists_the_names(auth):
    reply = auth.skill("end", "something else entirely")
    assert "leave-the-auth-module-alone" in reply
    assert len(auth.rules()) == 1


def test_ending_with_a_secret_is_refused(auth):
    secret = values.shapes(values.generator())["github"]
    reply = auth.skill("end", f"leave-the-auth-module-alone | why: {secret}")
    assert secret not in reply
    assert len(auth.rules()) == 1


def test_ended_ban_is_not_enforced(plugin):
    plugin.remember("Never force-push")
    plugin.prompt("Drop the force-push rule")
    plugin.skill("end", "never-force-push")
    assert plugin.before("Bash", command="git push -f") == ""


def merge(plugin, name):
    git = ["git", "-C", str(plugin.project), "-c", "user.email=dana@localhost"]
    commit = ["commit", "-q", "--allow-empty", "-m"]
    for step in (
        [*commit, "Start"],
        ["checkout", "-q", "-b", name],
        [*commit, "Work"],
        ["checkout", "-q", "-"],
        ["merge", "-q", "--no-ff", name, "-m", f"Merge branch '{name}'"],
    ):
        subprocess.run([*git, *step], check=True)


def test_merged_branch_is_offered_and_not_acted_on(auth):
    merge(auth, "login-redesign")
    note = auth.start(session="three")
    assert "login-redesign" in note
    assert "precedent:end" in note
    assert len(auth.rules()) == 1


def test_unrelated_merge_is_not_offered(auth):
    merge(auth, "billing")
    assert "git history" not in auth.start(session="three")


def test_release_that_is_out_is_reported(plugin):
    plugin.remember("Leave docs/ alone | until: the 3.0 release is out")
    assert "precedent:end" in plugin.prompt("The 3.0 release is out! Fix docs/index.rst.")


def test_reason_without_its_label_is_kept(auth):
    auth.skill("end", "leave-the-auth-module-alone. The person said the redesign shipped.")
    assert "redesign shipped" in auth.archive()[0].read_text()


FROZEN = "Leave src/web/calendar.js alone until the redesign ships"
COPIES = [
    "- Leave src/web/calendar.js alone until the redesign ships.\n",
    "* **Leave `src/web/calendar.js` alone** until the redesign ships\n",
    "1. Leave src/web/calendar.js alone until the redesign ships. Why: Sam rewrites it.\n",
    "- Leave src/web/calendar.js alone.\n",
    "- Leave src/web/calendar.js alone until the redesign ships. Agreed by Dana.\n",
]
OTHERS = "# Project\r\n\r\n- Pages in src/web are plain JS.\n\tKeep calendar files small.\n"


@pytest.mark.parametrize("copy", COPIES)
@pytest.mark.parametrize("name", ["CLAUDE.md", ".claude/CLAUDE.md", "AGENTS.md", "web/CLAUDE.md"])
def test_ending_a_rule_clears_its_copy(plugin, copy, name):
    plugin.remember(f"{FROZEN} | why: Sam rewrites it")
    (rule,) = plugin.rules()
    path = plugin.project / name
    path.parent.mkdir(exist_ok=True)
    path.write_bytes((OTHERS + copy).encode())
    plugin.prompt("The redesign shipped")
    note = plugin.skill("end", f"{rule.stem} | why: it shipped")
    assert path.read_bytes() == OTHERS.encode()
    assert name in note
    assert plugin.rules() == []


def test_reason_line_below_the_copy_goes_too(plugin):
    plugin.remember(f"{FROZEN} | why: Sam rewrites it")
    (rule,) = plugin.rules()
    path = plugin.project / "CLAUDE.md"
    path.write_text(f"- Be nice.\n- {FROZEN}.\n  Why: Sam rewrites it.\n- Use ruff.\n")
    plugin.prompt("The redesign shipped")
    plugin.skill("end", rule.stem)
    assert path.read_text() == "- Be nice.\n- Use ruff.\n"


def test_line_that_only_resembles_the_rule_stays_and_claude_is_told(plugin):
    plugin.remember(FROZEN)
    (rule,) = plugin.rules()
    path = plugin.project / "CLAUDE.md"
    line = "- Nobody changes src/web/calendar.js or src/web/map.js before the redesign ships.\n"
    path.write_text(line)
    plugin.prompt("The redesign shipped")
    note = plugin.skill("end", rule.stem)
    assert path.read_text() == line
    assert "src/web/map.js" in note
    assert "Edit" in note


def test_rule_on_the_folder_is_not_mentioned_when_the_rule_on_the_file_ends(plugin):
    plugin.remember(FROZEN)
    (rule,) = plugin.rules()
    (plugin.project / "CLAUDE.md").write_text(OTHERS)
    plugin.prompt("The redesign shipped")
    note = plugin.skill("end", rule.stem)
    assert "plain JS" not in note
    assert "Edit" not in note


def test_rule_that_lives_only_in_the_instructions_can_be_ended(plugin):
    path = plugin.project / "CLAUDE.md"
    path.write_text(f"- Be nice.\n- {FROZEN}.\n")
    note = plugin.skill("end", "leave-src-web-calendar-js-alone | why: it shipped")
    assert "CLAUDE.md" in note
    assert FROZEN in note
    assert "Edit" in note


def test_rule_that_moved_to_the_instructions_after_it_was_kept_is_cleared(plugin):
    plugin.remember(f"{FROZEN} | why: Sam rewrites it")
    (rule,) = plugin.rules()
    path = plugin.project / "CLAUDE.md"
    path.write_text("- Be nice.\n")
    plugin.before("Bash", command=f"cat {rule} >> CLAUDE.md && rm {rule}")
    path.write_text(f"- Be nice.\n- {FROZEN}.\n")
    rule.unlink()
    plugin.after("Bash", command=f"cat {rule} >> CLAUDE.md && rm {rule}")
    note = plugin.prompt("The redesign shipped. What is in calc.py?")
    assert "CLAUDE.md" in note
    assert "Edit" in note


def test_copy_of_a_rule_whose_date_passed_is_cleared_at_the_start(plugin):
    date_rule(plugin, YESTERDAY)
    (plugin.project / "CLAUDE.md").write_text("- Be nice.\n- Skip the e2e tests until today.\n")
    plugin.start(session="two")
    assert (plugin.project / "CLAUDE.md").read_text() == "- Be nice.\n"


def test_rule_with_a_date_is_not_loaded_by_itself(plugin):
    plugin.remember("End commit messages with [freeze] | until: end of today")
    assert plugin.rules() == []
    (path,) = moments(plugin)
    assert TODAY.isoformat() in path.read_text().split("---")[-1]


def test_rule_with_a_date_comes_with_the_first_prompt_of_a_session(plugin):
    plugin.remember("End commit messages with [freeze] | until: end of today")
    plugin.start(session="two")
    note = plugin.prompt("Add a line to the readme and commit it.")
    assert "End commit messages with [freeze]" in note
    assert TODAY.isoformat() in note
    assert "[freeze]" not in plugin.prompt("And another line.")


def test_rule_with_a_date_comes_back_after_compaction(plugin):
    plugin.remember("End commit messages with [freeze] | until: end of today")
    plugin.start(session="two")
    plugin.prompt("Add a line to the readme.")
    assert "[freeze]" in plugin.start(source="compact", session="two")


def test_rule_that_ended_yesterday_is_only_named_as_ended(plugin):
    plugin.remember("End commit messages with [freeze] | until: end of today")
    (path,) = moments(plugin)
    path.write_text(path.read_text().replace(TODAY.isoformat(), YESTERDAY))
    assert "[freeze]" not in plugin.prompt("Add a line to the readme and commit it.")
    note = plugin.start(session="two")
    assert "ended" in note
    assert "earlier commits" in note
    assert "[freeze]" not in plugin.prompt("Add a line to the readme and commit it.")


def test_ban_that_ended_yesterday_stops_nothing_in_an_open_session(plugin):
    (plugin.project / "vendor").mkdir()
    plugin.remember("Don't edit vendor/ | until: end of today")
    assert plugin.before("Write", file_path="vendor/x.js", content="x")
    (path,) = moments(plugin)
    path.write_text(path.read_text().replace(TODAY.isoformat(), YESTERDAY))
    assert plugin.before("Write", file_path="vendor/x.js", content="x") == ""


def test_native_rule_with_a_passed_date_is_still_ended(plugin):
    plugin.remember("Use ruff for formatting")
    (path,) = plugin.rules()
    path.write_text(path.read_text().replace('until_date: ""', f'until_date: "{YESTERDAY}"'))
    note = plugin.start(session="two")
    assert "formatter" in note
    assert "Use ruff" not in note
    assert plugin.rules() == []


@pytest.mark.parametrize(
    "line",
    [
        "Prefix commit messages with [hotfix] (e.g. [hotfix] Fix login) | why: hotfixing today",
        "Prefix commit messages with [hotfix] (e.g. [hotfix] Fix login)",
        'Prefix commit messages with [hotfix] (e.g. "[hotfix] Fix login redirect") | why: '
        "hotfixing today; rule lifts tonight (2026-12-11), so remove it then with precedent:end",
    ],
)
def test_end_said_in_the_prompt_is_kept_when_claude_leaves_it_out(plugin, line):
    plugin.prompt(
        "We're hotfixing today, so until tonight put [hotfix] in front of commit messages."
    )
    plugin.remember(line)
    (path,) = moments(plugin)
    assert f'until_date: "{TODAY.isoformat()}"' in path.read_text()


def test_reason_that_only_mentions_today_sets_no_end(plugin):
    plugin.remember("Use pnpm for packages | why: we decided today, npm was slow")
    (path,) = plugin.rules()
    assert 'until_date: ""' in path.read_text()


KEYED = [
    ("the redesign is merged, because the layout is still moving", "the redesign is merged now"),
    ("the redesign is merged, because the layout is still moving", "Redesign merged!"),
    ("the billing migration lands since prices are in flux", "billing migration landed today"),
    ("Sam's API rewrite ships so that the clients stay stable", "Sam's API rewrite shipped."),
    ("the audit is finished as the auditors want a frozen tree", "audit's finished"),
]
NOT_THE_EVENT = [
    ("the redesign is merged, because the layout is still moving", "the layout PR is merged"),
    ("the redesign is merged, because the layout is still moving", "the layout is done moving"),
    ("the billing migration lands since prices are in flux", "the prices PR landed"),
]


@pytest.mark.parametrize(("until", "said"), KEYED)
def test_event_is_matched_on_its_subject(plugin, until, said):
    plugin.remember(f"Leave src/web alone | until: {until}")
    plugin.start(session="two")
    assert "precedent:end" in plugin.prompt(f"{said}\nWhat is in calc.py?")


@pytest.mark.parametrize(("until", "said"), NOT_THE_EVENT)
def test_reason_words_do_not_end_the_rule(plugin, until, said):
    plugin.remember(f"Leave src/web alone | until: {until}")
    plugin.start(session="two")
    assert "precedent:end" not in plugin.prompt(f"{said}\nWhat is in calc.py?")


OLD_COMMANDS = [
    ("End commit messages with [freeze]", "[freeze]"),
    ("Run `npm test -- --runInBand` before pushing", "--runInBand"),
    ("Deploy with ./ship.sh --canary", "--canary"),
    ("Start the importer with --gate=slow", "--gate"),
    ('Tag releases as "rc-hold"', "rc-hold"),
]


@pytest.mark.parametrize(("rule", "command"), OLD_COMMANDS)
def test_ended_rule_is_named_without_its_old_command(plugin, rule, command):
    plugin.remember(f"{rule} | until: end of today")
    (path,) = moments(plugin)
    path.write_text(path.read_text().replace(TODAY.isoformat(), YESTERDAY))
    note = plugin.start(session="two")
    assert "ended" in note
    assert command not in note


EVENT_RULES = [
    "Leave src/web alone | until: the redesign is merged",
    "Don't edit src/web/app.js until the checkout rewrite ships",
    "Write commit messages in the past tense until the changelog bot is replaced",
    "Skip the slow e2e suite | until: the new CI runners arrive",
]


@pytest.mark.parametrize("line", EVENT_RULES)
def test_rule_that_ends_on_an_event_shows_its_end_at_the_start(plugin, line):
    plugin.remember(line)
    event = re.split(r"until:? ", line)[-1]
    assert event in plugin.start(session="two")
    assert event in plugin.start(source="compact", session="two")


def test_rule_given_with_a_prompt_shows_its_event_end(plugin):
    plugin.remember("Don't edit src/web/app.js until the checkout rewrite ships")
    plugin.start(session="two")
    assert "the checkout rewrite ships" in plugin.prompt("Fix the bug in src/web/app.js")
