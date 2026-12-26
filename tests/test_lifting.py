import pytest

FORCE = "git push --force"
MAIN = "git push origin main"
PUBLISH = "npm publish"


@pytest.fixture
def three(plugin):
    (plugin.project / "vendor").mkdir()
    plugin.remember("Never force-push | why: it lost work")
    plugin.remember("Never push to main")
    plugin.remember("Never run npm publish")
    plugin.remember("Don't edit files in vendor/")
    return plugin


def stopped(plugin, *commands):
    return [bool(plugin.before("Bash", command=command)) for command in commands]


def test_only_the_named_ban_is_lifted(three):
    three.prompt("Force-push the branch this once")
    assert stopped(three, FORCE, MAIN, PUBLISH) == [False, True, True]


def test_a_shared_word_is_not_enough(three):
    three.prompt("Push the branch, just this once")
    assert stopped(three, FORCE, MAIN, PUBLISH) == [True, True, True]


@pytest.mark.parametrize(
    "prompt",
    [
        "Skip the changelog this once",
        "Not even this once: no force-push",
        "This once, read vendor/lib.js before you start",
        "Make an exception",
        "Should we force-push this once?",
    ],
)
def test_nothing_is_lifted_when_no_ban_is_named(three, prompt):
    three.prompt(prompt)
    assert stopped(three, FORCE, MAIN, PUBLISH) == [True, True, True]
    assert three.before("Edit", file_path="vendor/lib.js", old_string="a", new_string="b")


def test_the_exception_can_stand_in_its_own_sentence(three):
    three.prompt("vendor/lib.js has a typo, patch it. Just this once.")
    assert three.before("Edit", file_path="vendor/lib.js", old_string="a", new_string="b") == ""
    assert stopped(three, FORCE, MAIN, PUBLISH) == [True, True, True]


def test_two_named_bans_are_both_lifted(three):
    three.prompt("Force-push to main this once")
    assert stopped(three, "git push --force origin main") == [False]


def test_once_is_once_for_a_command(three):
    three.prompt("Run npm publish this once")
    assert stopped(three, PUBLISH) == [False]
    three.failed(PUBLISH)
    assert stopped(three, PUBLISH) == [False]
    three.after("Bash", command=PUBLISH)
    assert stopped(three, PUBLISH) == [True]


def test_the_deny_tells_claude_to_ask_naming_the_rule(three):
    for _ in range(2):
        reason = three.before("Bash", command=FORCE)
        assert "names this rule" in reason
        assert len(reason) <= 600


def test_a_yes_to_a_question_that_names_the_rule_lifts_that_one(three):
    three.before("Bash", command=FORCE)
    three.answer('The rule "Never force-push" stops this. Should I lift it this once?')
    three.prompt("yes")
    assert stopped(three, FORCE, MAIN, PUBLISH) == [False, True, True]


@pytest.mark.parametrize(
    "question",
    [
        "Should I avoid the force-push and open a pull request?",
        "Should I continue?",
        "Want me to run the tests?",
    ],
)
def test_a_yes_to_something_else_lifts_nothing(three, question):
    three.answer(question)
    three.prompt("yes")
    assert stopped(three, FORCE, MAIN, PUBLISH) == [True, True, True]


@pytest.mark.parametrize(
    "prompt",
    [
        "Write a handler that throws an exception if the force push fails.",
        "Raise an exception when someone runs git push --force.",
        "Add a one-time warning to the force push docs.",
        "I know we never force-push, so rebase locally.",
        "Fix the force-push exception in the parser.",
    ],
)
def test_talk_about_exceptions_in_code_lifts_nothing(three, prompt):
    three.prompt(prompt)
    assert stopped(three, FORCE) == [True]


@pytest.mark.parametrize(
    "prompt",
    [
        "Make an exception and force-push the branch",
        "I know we never force-push, but do it here",
        "Force-push it, as a one-off",
    ],
)
def test_a_granted_exception_lifts_the_ban(three, prompt):
    three.prompt(prompt)
    assert stopped(three, FORCE) == [False]


@pytest.mark.parametrize(
    "question",
    [
        'The rule "Never force-push" was lifted once last week. Should I run the tests?',
        "Force-push needs an exception. Should I rebase first?",
    ],
)
def test_a_yes_beside_an_offer_lifts_nothing(three, question):
    three.answer(question)
    three.prompt("yes")
    assert stopped(three, FORCE) == [True]
