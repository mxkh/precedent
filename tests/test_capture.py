import pytest
import values
from precedent.detect import statements

SECRET = values.shapes(values.generator())["github"]

STRONG = [
    "Use ruff for formatting.",
    "Don't use moment here, ever.",
    "Don't use moment here.",
    "Never edit an existing migration.",
    "Always run the linter before committing",
    "From now on commit messages start with the ticket number.",
    "Add a users endpoint, and from now on all endpoints return camelCase.",
    "We agreed to keep the API versioned.",
    "Btw we decided to drop Redux because it was too much boilerplate.",
    "We're using pnpm now, not npm.",
    "We switched from black to ruff last week.",
    "Leave the billing module alone until the redesign is merged.",
    "Please leave src/auth alone, Sam is rewriting it.",
    "The vendor folder is off limits.",
    "Skip the e2e tests for the rest of today.",
    "Use tabs instead of spaces.",
    "Prefer composition over inheritance.",
    "Avoid default exports.",
    "All API handlers must validate their input.",
    "Every endpoint needs a test.",
    "Migrations are append-only.",
    "Let's stick with Postgres.",
    "Actually, scratch that, go back to black.",
    "I changed my mind, use spaces after all.",
    "Only the platform team edits infra/.",
    "Do not force-push, ever.",
    "In this repo we write tests with vitest.",
    "Our convention is kebab-case for file names.",
    "Remember that the API is frozen.",
    "No more default exports please.",
    "Stop using lodash.",
    "Please don't touch the generated files.",
    "When you write release notes, group changes by type.",
    "Commit messages should be in the imperative mood.",
    "Keep in mind that prices are in cents.",
    "hey, quick thing: dates are always UTC in this project",
    "The line length is 100 from here on.",
    "api.gen.ts is generated, edit schema.ts instead",
    "Please remember for next time: staging runs on port 9000",
    "Note for later, the CI box is slow so we cache builds",
    "the demo starts at noon, keep that in mind",
    "we seed staging from the dump, write that down",
    "you should never call the payments API from the frontend",
    "In db/migrations every file starts with the line '-- owner: platform'.",
    "Each component has its own stylesheet next to it.",
    "In this folder, all queries end with a semicolon.",
    "Files in the migrations folder need an owner line at the top.",
    "fyi scripts under tools/ start with a usage line",
    "Endpoints in the admin module require a role check.",
    "For the next sessions: staging runs on port 9000.",
    "We'll be using the new registry.",
    "Every script under db/migrations opens with '-- owner: platform'.",
    "we have this thing that migrations begin with a comment, audit wants it",
    "Our reports close with a total.",
    "Migrations carry an owner line, that's our habit.",
    "Formatting is ruff, line length 100.",
    "Formatter: ruff.",
    "The linter is eslint.",
    "Line length is 120.",
    "Ruff for formatting, 100 columns.",
    "Tests run on vitest.",
    "Our package manager is pnpm.",
    "Indentation is two spaces.",
    "Dates go through dayjs.",
    "Commit messages are in the imperative mood.",
    "Database: postgres 16.",
    "Pages in src/web are plain JS, no TypeScript there.",
    "Handlers under api/ are thin, logic lives in services.",
]
WEAK = [
    "Don't change the tests yet.",
    "Fix the bug but don't touch the tests.",
    "Only show me the diff.",
    "Make sure it must compile.",
    "I prefer the second option.",
    "For now, don't commit anything.",
    "Every price on the site shows two decimals.",
    "Don't use a class in this function.",
]
NONE = [
    "What does this do?",
    "Why do we always get a 404?",
    "Should we never use moment?",
    "Can you use ruff for this?",
    "Add a function that sums a list.",
    "Fix the failing test in test_users.py.",
    "Explain how the cache works.",
    "Never mind.",
    "Don't worry about it.",
    "I don't know why it fails.",
    "I think tabs are nicer than spaces.",
    "It always fails on CI.",
    "The test never passes.",
    "Thanks, looks good.",
    "Rename foo to bar.",
    "Use a dict for the cache.",
    "The build hangs until I press a key.",
    "Wait until the server is up and run the tests.",
    "Show today's date in the footer.",
    "That is the only file.",
    "Every request returns a 500 error.",
    "All tests have failed since this morning.",
    "Each page has a bug in the header.",
    "users need a phone column, write the next file for that",
    "The report needs a total row.",
    "Add a test for every file that has no test.",
    "Formatting is broken.",
    "Linting is slow on this machine.",
    "The formatter is fine.",
    "Run ruff on calc.py.",
    "The linter printed 100 errors.",
    "Formatting took 12 seconds.",
    "Is the formatter ruff?",
    "The tests are red.",
]


@pytest.mark.parametrize("text", STRONG)
def test_lasting_statement_is_strong(text):
    assert statements(text) == [(text, True)]


@pytest.mark.parametrize("text", WEAK)
def test_statement_about_the_task_is_weak(text):
    assert statements(text) == [(text, False)]


@pytest.mark.parametrize("text", NONE)
def test_ordinary_text_is_not_a_statement(text):
    assert statements(text) == []


@pytest.mark.parametrize(
    "frame",
    [
        "```\n{}\n```",
        "> {}",
        "<pasted_content id=1>\n{}\n</pasted_content id=1>",
        'The doc says "{}"',
        "The comment reads `{}`",
    ],
)
def test_text_that_is_not_the_persons_own_is_skipped(frame):
    assert statements(frame.format("Never edit an existing migration.")) == []


def test_statement_is_found_among_other_text():
    text = "Fix the login bug.\n\nAlso, never edit an existing migration. Thanks!"
    assert statements(text) == [("Also, never edit an existing migration.", True)]


def test_first_prompt_gets_the_note_and_later_ones_do_not(plugin):
    assert "precedent:remember" in plugin.prompt("Add a function that sums a list.")
    assert plugin.prompt("Now add a test.") == ""


def test_statement_is_pointed_out_with_the_prompt(plugin):
    plugin.prompt("Hello")
    note = plugin.prompt("Never edit an existing migration.")
    assert "Never edit an existing migration." in note
    assert "precedent:remember" in note


def test_unrecorded_statement_is_asked_about_once(plugin):
    plugin.prompt("Never edit an existing migration.")
    question = plugin.stop()
    assert "Never edit an existing migration." in question
    assert "precedent:remember" in question
    assert plugin.stop() == ""


def test_no_question_while_claude_is_answering_one(plugin):
    plugin.prompt("Never edit an existing migration.")
    assert plugin.context("Stop", stop_hook_active=True) == ""


def test_recorded_statement_is_not_asked_about(plugin):
    plugin.prompt("Never edit an existing migration.")
    plugin.remember("Existing migrations are never edited")
    assert plugin.stop() == ""


def test_one_of_two_statements_recorded_leaves_the_other(plugin):
    plugin.prompt("Never edit an existing migration. Use tabs instead of spaces.")
    plugin.remember("Never edit an existing migration")
    question = plugin.stop()
    assert "tabs" in question
    assert "migration" not in question


@pytest.mark.parametrize("text", [*WEAK, *NONE])
def test_no_question_without_a_strong_statement(plugin, text):
    plugin.prompt(text)
    assert plugin.stop() == ""
    assert plugin.files() == []


def test_next_prompt_can_be_asked_about_again(plugin):
    plugin.prompt("Never edit an existing migration.")
    plugin.stop()
    plugin.prompt("Use tabs instead of spaces.")
    question = plugin.stop()
    assert "tabs" in question
    assert "migration" not in question


def test_background_agent_text_is_ignored(plugin):
    fields = {"prompt": "Never edit an existing migration.", "agent_id": "a1"}
    assert plugin.context("UserPromptSubmit", **fields) == ""
    assert plugin.stop() == ""


def test_statement_with_a_secret_is_never_quoted(plugin):
    (plugin.project / ".env").write_text(f"DEPLOY_TOKEN={SECRET}\n")
    note = plugin.prompt(f"Always deploy with the token {SECRET}.")
    assert SECRET not in note
    assert "secret" in note
    assert "DEPLOY_TOKEN" in note
    question = plugin.stop()
    assert SECRET not in question
    assert "pointer" in question.casefold()
    assert "read from DEPLOY_TOKEN" in question


def test_question_names_the_one_variable_that_holds_the_value(plugin):
    (plugin.project / ".env").write_text(f"OTHER_KEY=q1w2e3r4t5\nDEPLOY_TOKEN={SECRET}\n")
    note = plugin.prompt(f"Always deploy with the token {SECRET}.")
    question = plugin.stop()
    for text in (note, question):
        assert "under the name DEPLOY_TOKEN" in text
        assert "OTHER_KEY" not in text


def test_statement_with_an_end_is_worth_keeping_until_then(plugin):
    note = plugin.prompt("For the rest of today, every commit message ends with [freeze].")
    question = plugin.stop()
    for text in (note, question):
        assert "until: the end of today" in text
        assert "other sessions" in text
    assert len(note) <= 450


def test_secret_the_person_wants_remembered_is_asked_about(plugin):
    (plugin.project / ".env").write_text(f"DEPLOY_TOKEN={SECRET}\n")
    plugin.prompt(f"Please remember for next time: deploy token = {SECRET}")
    assert "read from DEPLOY_TOKEN" in plugin.stop()


def test_secret_outside_a_statement_gets_a_note_but_no_question(plugin):
    note = plugin.prompt(f"Test the login, {SECRET} works.")
    assert "secret" in note
    assert plugin.stop() == ""


def test_texts_stay_within_their_budgets(plugin):
    long = " ".join(f"Never edit file{n} because {'reason ' * 30}." for n in range(6))
    for text in ("Hello", STRONG[0], long, f"Always use {SECRET}."):
        plugin.session = text[:20]
        assert len(plugin.prompt(text)) <= 900
        assert len(plugin.stop()) <= 600
    plugin.session = "budget"
    assert len(plugin.prompt("Hello")) <= 400
    assert len(plugin.prompt(STRONG[0])) <= 400


def test_rule_the_files_do_not_follow_yet_is_still_a_rule(plugin):
    plugin.prompt("Every script under db/migrations opens with an owner line.")
    assert "not follow yet" in plugin.stop()
