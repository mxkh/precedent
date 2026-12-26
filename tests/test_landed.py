import subprocess

import pytest

RULE = "Leave the auth module alone | until: the login redesign is merged"


def git(plugin, *arguments):
    command = ["git", "-C", str(plugin.project), "-c", "user.email=dana@example.test"]
    subprocess.run([*command, *arguments], check=True, capture_output=True)


def commit(plugin, subject, body=""):
    message = ["-m", subject, *(["-m", body] if body else [])]
    git(plugin, "commit", "-q", "--allow-empty", *message)


@pytest.fixture
def auth(plugin):
    git(plugin, "symbolic-ref", "HEAD", "refs/heads/main")
    commit(plugin, "Start of the project")
    plugin.remember(RULE)
    return plugin


@pytest.mark.parametrize(
    "subject",
    [
        "Login redesign (#42)",
        "feat(auth): redesign the login page (#118)",
        "Redesign login form",
        "Merge pull request #7 from team/login-redesign",
        "Merge branch 'login-redesign'",
    ],
)
def test_squash_rebase_and_merge_commits_are_all_offered(auth, subject):
    commit(auth, subject)
    note = auth.start(session="two")
    assert f'has "{subject}"' in note
    assert "precedent:end" in note
    assert len(auth.rules()) == 1


@pytest.mark.parametrize(
    "subject",
    [
        "WIP login redesign",
        "Start the login redesign (#40)",
        'Revert "Login redesign (#42)"',
        "Docs for the login redesign (#41)",
        "Add icons for the login redesign (#39)",
        "Login redesign, part 1",
        "Fix a typo in the billing page (#42)",
    ],
)
def test_other_or_unfinished_work_is_not_offered(auth, subject):
    commit(auth, subject)
    assert "git history" not in auth.start(session="two")


def test_the_body_of_a_squash_commit_counts(auth):
    commit(auth, "Auth v2 (#42)", "* Login redesign\n* New icons")
    assert "Auth v2 (#42)" in auth.start(session="two")


def test_work_on_an_unmerged_branch_is_not_offered(auth):
    git(auth, "checkout", "-q", "-b", "login-redesign")
    commit(auth, "Login redesign")
    assert "git history" not in auth.start(session="two")


def test_the_remote_main_branch_counts(auth):
    git(auth, "checkout", "-q", "-b", "other")
    commit(auth, "Login redesign (#42)")
    git(auth, "update-ref", "refs/remotes/origin/main", "HEAD")
    git(auth, "checkout", "-q", "main")
    assert "Login redesign (#42)" in auth.start(session="two")


@pytest.mark.parametrize(
    ("until", "subject", "found"),
    [
        ("PR #42 is merged", "Rework the cache (#42)", True),
        ("PR #42 is merged", "Rework the cache (#421)", False),
        ("ABC-77 lands", "ABC-77 allow partial refunds", True),
        ("ABC-77 lands", "ABC-78 allow partial refunds", False),
        ("release 5.0 is merged", "Release 5.0 (#9)", True),
        ("release 5.0 is merged", "Release 4.9 (#8)", False),
    ],
)
def test_numbers_have_to_match(plugin, until, subject, found):
    git(plugin, "symbolic-ref", "HEAD", "refs/heads/main")
    plugin.remember(f"Leave the old code alone | until: {until}")
    commit(plugin, subject)
    assert ("git history" in plugin.start(session="two")) is found


def test_a_pull_in_the_middle_of_a_session_offers_it_once(auth):
    commit(auth, "Login redesign (#42)")
    assert "Login redesign (#42)" in auth.after("Bash", command="git pull")
    assert auth.after("Bash", command="git pull") == ""
    assert auth.after("Bash", command="ls") == ""


@pytest.mark.parametrize(
    ("until", "subject"),
    [
        ("version 3.2 is out", "Release 3.2.0"),
        ("we replaced moment with date-fns", "Swap moment for date-fns across the app"),
        ("Python 3.8 support is dropped", "Drop support for Python 3.8 (#133)"),
        ("the export service is split out", "Extract export service into its own repo"),
        ("the new checkout is live", "Turn on new checkout for all customers"),
    ],
)
def test_other_words_for_the_same_change_are_recognised(plugin, until, subject):
    git(plugin, "symbolic-ref", "HEAD", "refs/heads/main")
    plugin.remember(f"Leave the old code alone | until: {until}")
    commit(plugin, subject)
    assert f'has "{subject}"' in plugin.start(session="two")


@pytest.mark.parametrize(
    ("until", "subjects"),
    [
        ("PR 77 is merged", ["Add 77 missing country codes (#174)", "Speed up the list (#177)"]),
        ("SSO is merged", ["Merge branch 'main' into feature/sso"]),
        ("we've moved off Bootstrap", ["Upgrade Bootstrap to 5.3 (#31)"]),
        ("the old billing module is removed", ["Deprecate legacy billing module"]),
        (
            "the permissions rework lands",
            ["Rework permissions (#4)", 'Revert "Rework permissions (#4)"'],
        ),
        ("version 3.2 is out", ["Bump lodash to 3.2.0"]),
    ],
)
def test_a_change_that_is_still_open_is_not_offered(plugin, until, subjects):
    git(plugin, "symbolic-ref", "HEAD", "refs/heads/main")
    plugin.remember(f"Leave the old code alone | until: {until}")
    for subject in subjects:
        commit(plugin, subject)
    assert "git history" not in plugin.start(session="two")


@pytest.mark.parametrize(
    ("until", "subject"),
    [
        ("the redesign is merged", "Fix redesign layout on mobile"),
        ("the redesign is merged", "Remove redesign flag"),
        ("the redesign is merged", "Update redesign copy"),
        ("the payments migration is merged", "Move payments icons"),
        ("the payments migration is merged", "Use payments sandbox in tests"),
        ("PR 42 is merged", "Follow-up to #42"),
        ("we ship version 3.2", "Bump lodash version to 3.2"),
    ],
)
def test_a_commit_around_the_change_is_not_the_change(plugin, until, subject):
    git(plugin, "symbolic-ref", "HEAD", "refs/heads/main")
    plugin.remember(f"Leave the old code alone | until: {until}")
    commit(plugin, subject)
    assert "git history" not in plugin.start(session="two")
