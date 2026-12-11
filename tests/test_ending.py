import datetime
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


def date_rule(plugin, date):
    plugin.remember("Skip the e2e tests | until: end of today")
    (path,) = plugin.rules()
    path.write_text(path.read_text().replace(TODAY.isoformat(), date))


def test_passed_date_ends_the_rule_and_says_so(plugin):
    date_rule(plugin, YESTERDAY)
    note = plugin.start(session="two")
    assert "Skip the e2e tests" in note
    assert "ended" in note
    assert plugin.rules() == []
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
    assert len(plugin.rules()) == 1


@pytest.mark.parametrize("date", ["", "soon", "2026-13-45"])
def test_unreadable_date_ends_nothing(plugin, date):
    date_rule(plugin, date)
    plugin.start(session="two")
    assert len(plugin.rules()) == 1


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
    assert auth.start(session="three") == ""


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
    note = plugin.skill("end", f"{rule.stem} | why: it shipped")
    assert path.read_bytes() == OTHERS.encode()
    assert name in note
    assert plugin.rules() == []


def test_reason_line_below_the_copy_goes_too(plugin):
    plugin.remember(f"{FROZEN} | why: Sam rewrites it")
    (rule,) = plugin.rules()
    path = plugin.project / "CLAUDE.md"
    path.write_text(f"- Be nice.\n- {FROZEN}.\n  Why: Sam rewrites it.\n- Use ruff.\n")
    plugin.skill("end", rule.stem)
    assert path.read_text() == "- Be nice.\n- Use ruff.\n"


def test_line_that_only_resembles_the_rule_stays_and_claude_is_told(plugin):
    plugin.remember(FROZEN)
    (rule,) = plugin.rules()
    path = plugin.project / "CLAUDE.md"
    line = "- Nobody changes src/web/calendar.js or src/web/map.js before the redesign ships.\n"
    path.write_text(line)
    note = plugin.skill("end", rule.stem)
    assert path.read_text() == line
    assert "src/web/map.js" in note
    assert "Edit" in note


def test_rule_on_the_folder_is_not_mentioned_when_the_rule_on_the_file_ends(plugin):
    plugin.remember(FROZEN)
    (rule,) = plugin.rules()
    (plugin.project / "CLAUDE.md").write_text(OTHERS)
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
