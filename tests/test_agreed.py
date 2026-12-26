import pytest
import values


def agree(plugin, proposal, reply="yes, do that"):
    plugin.prompt("How should we go about this?")
    plugin.answer(proposal)
    return plugin.prompt(reply)


@pytest.mark.parametrize(
    "reply",
    [
        "yes, do that",
        "Yes",
        "sure, go ahead",
        "ok",
        "sounds good to me",
        "👍",
        "так, давай",
        "adopt",
        "please",
        "only pnpm, yes",
        "1000% yes",
        "fair, make it a rule",
        "going with that",
    ],
)
def test_a_plain_yes_points_at_the_proposal(plugin, reply):
    note = agree(plugin, "Should we always use pnpm in this repo from now on?", reply)
    assert "agreed" in note
    assert "always use pnpm" in note
    assert "precedent:remember" in note


def test_the_question_can_point_back_at_the_sentence_before(plugin):
    note = agree(plugin, "I suggest keeping every migration in `db/changes`. Does that work?")
    assert "db/changes" in note


def test_only_the_last_answer_counts(plugin):
    plugin.prompt("Hello")
    plugin.answer("Should we always squash commits?")
    plugin.prompt("Not sure yet, show me the log first")
    plugin.answer("Here is the log. Want me to open the first commit?")
    assert plugin.prompt("yes") == ""


@pytest.mark.parametrize(
    "proposal",
    [
        "Want me to run the tests now?",
        "I can fix the typo in the README. Shall I?",
        "The build is green.",
        "Should I push the branch and open a pull request?",
        "There are 3 unused imports in `cart.ts`. Remove them?",
        "Should I retry the failed build?",
        "The migration is written. Run it on the local database now?",
    ],
)
def test_a_one_off_is_left_alone(plugin, proposal):
    assert "agreed" not in agree(plugin, proposal)
    assert plugin.stop() == ""


@pytest.mark.parametrize(
    "reply", ["no", "yes but only in tests/", "not now", "yes?", "What would that change?", "wait"]
)
def test_an_answer_that_is_not_a_plain_yes_is_not_agreement(plugin, reply):
    assert "agreed" not in agree(plugin, "Should we always use pnpm from now on?", reply)


def test_an_agreement_nobody_kept_is_asked_about_once(plugin):
    agree(plugin, "Should we always use pnpm in this repo from now on?")
    question = plugin.stop()
    assert "agreed to" in question
    assert "pnpm" in question
    assert plugin.stop() == ""


def test_a_kept_agreement_is_not_asked_about(plugin):
    agree(plugin, "Should we always use pnpm in this repo from now on?")
    plugin.remember("Always use pnpm")
    assert plugin.stop() == ""
    assert "Agreed by Dana" in plugin.rules()[0].read_text()


def test_a_secret_in_the_proposal_is_not_repeated(plugin):
    secret = values.shapes(values.generator())["github"]
    note = agree(plugin, f"Should we always use the token {secret} for deploys from now on?")
    assert secret not in note + plugin.stop()
    assert secret.encode() not in plugin.held()
