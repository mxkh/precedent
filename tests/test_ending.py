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
