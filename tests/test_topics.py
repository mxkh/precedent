import pytest
from precedent.topics import same_meaning, same_subject

SAME = [
    ("Use black for formatting", "Format with ruff"),
    ("Use npm", "Use pnpm instead of npm"),
    ("Keep lines under 80 characters", "The line length is 100"),
    ("Indent with tabs", "Use two spaces for indentation"),
    ("Use single quotes", "Use double quotes in strings"),
    ("Use jest for tests", "Tests run on vitest"),
    ("Use Python 3.9", "We are on Python 3.12"),
    ("Use dayjs for dates", "Use date-fns, not dayjs"),
    ("Use dayjs", "Use luxon for dates"),
    ("Never force-push", "Force-push is fine on feature branches"),
    ("API responses use camelCase keys", "API responses use snake_case keys"),
    ("Deploy on Fridays is not allowed", "Deploys on Fridays are fine"),
    ("End statements with semicolons", "No semicolons"),
    ("Don't touch src/web/calendar.js", "Never edit src/web/calendar.js"),
    ("src/web is frozen", "Don't change anything in src/web/"),
    ("Don't touch src/web/calendar.js", "src/web/calendar.js can be edited again"),
    ("Pages in src/web are plain JS", "Pages in src/web are written in TypeScript"),
]
DIFFERENT = [
    ("Use ruff for formatting", "Use pytest for tests"),
    ("Never edit vendor/", "Never edit migrations/"),
    ("Run npm test before pushing", "Use pnpm"),
    ("Never force-push", "Push only to feature branches after review"),
    ("All endpoints need a test", "All endpoints return JSON"),
    ("Use single quotes", "Never quote customers in the docs"),
    ("Prices are stored in cents", "Dates are stored in UTC"),
    ("Never log emails", "Never log passwords"),
    ("Pages in src/web are plain JS", "Don't touch src/web/calendar.js"),
    ("Pages in `src/web` are plain JS.", "`src/web/calendar.js` is off limits."),
    ("Never edit src/web/calendar.js", "Never edit src/web/map.js"),
    ("Tests for api/orders live in api/orders/tests", "Leave api/orders/legacy.py alone"),
    ("Templates in app/views use two columns", "Don't edit app/views/print.html"),
    ("Every file in db/seeds starts with a date", "Never delete db/seeds/base.sql"),
    ("src/web pages load no external scripts", "Don't touch src/web pages until Friday"),
]


@pytest.mark.parametrize(("old", "new"), SAME)
def test_two_instructions_on_one_subject(old, new):
    assert same_subject(old, new)
    assert same_subject(new, old)


@pytest.mark.parametrize(("old", "new"), DIFFERENT)
def test_two_subjects(old, new):
    assert not same_subject(old, new)
    assert not same_subject(new, old)


def test_same_meaning():
    assert same_meaning("Use ruff for formatting.", "use ruff for formatting")
    assert same_meaning("Please always use ruff for formatting", "Use ruff for formatting")
    assert not same_meaning("Use ruff for formatting", "Never use ruff for formatting")
    assert not same_meaning("Use tabs", "Use spaces")


def rule_texts(plugin):
    return [path.read_text() for path in plugin.rules()]


def test_second_rule_on_a_subject_is_refused_once_with_the_old_text(plugin):
    plugin.remember("Format with black, line length 100")
    plugin.start(session="two")
    reason = plugin.remember("Use ruff for formatting")
    assert "Format with black, line length 100" in reason
    assert "format-with-black" in reason
    assert len(reason) <= 600
    plugin.remember("Format with ruff, line length 100")
    (text,) = rule_texts(plugin)
    assert "ruff" in text
    (old,) = plugin.archive()
    assert 'replaced_by: "format-with-ruff-line-length-100"' in old.read_text()


def test_naming_the_rule_replaces_it_at_once(plugin):
    plugin.remember("Use dayjs for dates")
    plugin.remember("Use the standard library for calendars | replaces: use-dayjs-for-dates")
    assert len(plugin.rules()) == 1
    assert len(plugin.archive()) == 1


def test_naming_an_unknown_rule_still_keeps_the_new_one(plugin):
    plugin.remember("Use dayjs for dates | replaces: something")
    assert len(plugin.rules()) == 1


def test_same_rule_again_is_refused_as_known(plugin):
    plugin.remember("Use ruff for formatting")
    assert "already" in plugin.remember("Please use ruff for formatting")
    assert "already" in plugin.remember("Use ruff for formatting")
    assert len(plugin.rules()) == 1
    assert plugin.archive() == []


def test_different_scopes_are_different_subjects(plugin):
    for name in ("web", "api"):
        (plugin.project / name).mkdir()
    plugin.remember("Use tabs | where: web/")
    plugin.remember("Use two spaces for indentation | where: api/")
    assert len(plugin.rules()) == 2


STYLE = "# Style\n\n- Format with black, 100 columns.\n- Be nice.\n"


def test_line_in_the_instructions_on_the_subject_is_named(plugin):
    (plugin.project / "CLAUDE.md").write_text(STYLE)
    for _ in range(2):
        reason = plugin.remember("Use ruff for formatting")
        assert "Format with black, 100 columns." in reason
        assert "Edit" in reason
        assert "approve" in reason
        assert len(reason) <= 600
    assert plugin.rules() == []
    assert (plugin.project / "CLAUDE.md").read_text() == STYLE


def test_prompt_against_a_written_line_is_told_how_to_update_it(plugin):
    (plugin.project / "CLAUDE.md").write_text("- Use npm for packages, and commit the lockfile.\n")
    note = plugin.prompt("npm is too slow in CI so we switched to pnpm. What does calc.py do?")
    question = plugin.stop()
    for text in (note, question):
        assert "commit the lockfile" in text
        assert "approve" in text
        assert len(text) <= 700


def test_line_in_the_instructions_with_the_same_meaning_is_enough(plugin):
    (plugin.project / "CLAUDE.md").write_text("- Use ruff for formatting\n")
    assert "already" in plugin.remember("Use ruff for formatting")
    assert plugin.rules() == []


def test_loose_match_in_the_instructions_is_refused_only_once(plugin):
    (plugin.project / "CLAUDE.md").write_text("- Deploys on Fridays are fine\n")
    assert plugin.remember("Never deploy on Fridays")
    plugin.remember("Never deploy on Fridays")
    assert len(plugin.rules()) == 1


def edit(plugin, old, new, name="CLAUDE.md"):
    path = str(plugin.project / name)
    return plugin.before("Edit", file_path=path, old_string=old, new_string=new)


def test_edit_that_adds_a_second_line_on_a_subject_is_refused_once(plugin):
    (plugin.project / "CLAUDE.md").write_text("- Format with black.\n- Be nice.\n")
    reason = edit(plugin, "- Be nice.", "- Be nice.\n- Use ruff for formatting.")
    assert "Format with black." in reason
    assert edit(plugin, "- Be nice.", "- Be nice.\n- Use ruff for formatting.") == ""


def test_edit_that_replaces_the_line_is_allowed(plugin):
    (plugin.project / "CLAUDE.md").write_text("- Format with black.\n- Be nice.\n")
    assert edit(plugin, "- Format with black.", "- Use ruff for formatting.") == ""


def test_rewrite_that_keeps_both_lines_is_refused_once(plugin):
    path = plugin.project / "CLAUDE.md"
    path.write_text("- Format with black.\n")
    content = "- Format with black.\n- Use ruff for formatting.\n"
    assert plugin.before("Write", file_path=str(path), content=content)
    content = "- Use ruff for formatting.\n"
    assert plugin.before("Write", file_path=str(path), content=content) == ""


def test_edit_that_repeats_a_kept_rule_is_refused_once(plugin):
    plugin.remember("Format with black")
    (plugin.project / "CLAUDE.md").write_text("- Be nice.\n")
    reason = edit(plugin, "- Be nice.", "- Be nice.\n- Use ruff for formatting.")
    assert "Format with black" in reason


def test_new_file_with_many_subjects_is_allowed(plugin):
    path = plugin.project / "CLAUDE.md"
    content = (
        "# Project\n\n- Use ruff for formatting.\n- Use pytest for tests.\n- Never force-push.\n"
    )
    assert plugin.before("Write", file_path=str(path), content=content) == ""


def test_rule_on_a_file_does_not_replace_the_rule_on_its_folder(plugin):
    (plugin.project / "src/web").mkdir(parents=True)
    (plugin.project / "src/web/calendar.js").write_text("")
    plugin.remember("Pages in src/web are plain JS")
    plugin.remember("Don't touch src/web/calendar.js")
    assert len(plugin.rules()) == 2
    assert plugin.archive() == []


def test_line_on_the_folder_does_not_stop_a_rule_on_the_file(plugin):
    (plugin.project / "CLAUDE.md").write_text("- Pages in src/web are plain JS.\n")
    plugin.remember("Don't touch src/web/calendar.js")
    assert len(plugin.rules()) == 1


PLAIN = "Formatting is ruff, line length 100."


def test_plain_statement_names_the_rule_it_updates(plugin):
    plugin.remember("Use ruff for formatting, skip the generated files | why: black was slow")
    plugin.start(session="two")
    note = plugin.prompt(f"{PLAIN} What is in calc.py?")
    assert "skip the generated files" in note
    assert "precedent:remember" in note
    assert "replaces: use-ruff-for-formatting-skip-the-generated-files" in note
    assert len(note) <= 1200
    question = plugin.stop()
    assert "skip the generated files" in question
    assert len(question) <= 700


def test_replacing_with_the_same_choice_keeps_the_reason_and_the_scope(plugin):
    (plugin.project / "api").mkdir()
    plugin.remember("Use ruff for formatting | why: black was slow | where: api/")
    (old,) = plugin.rules()
    plugin.start(session="two")
    plugin.prompt(PLAIN)
    plugin.remember(f"Formatting is ruff, line length 100 | replaces: {old.stem}")
    (path,) = plugin.rules()
    text = path.read_text()
    assert "line length 100" in text
    assert "Why: black was slow." in text
    assert "api/**" in text
    assert len(plugin.archive()) == 1


def test_replacing_with_another_choice_drops_the_reason(plugin):
    plugin.remember("Use black for formatting | why: ruff was not ready")
    plugin.remember("Formatting is ruff | replaces: use-black-for-formatting")
    (path,) = plugin.rules()
    assert "not ready" not in path.read_text()


def test_replacing_shows_the_reason_that_would_be_lost(plugin):
    plugin.remember("Use black for formatting, line length 88 | why: the team knows it")
    plugin.start(session="two")
    reason = plugin.remember("Formatting is ruff, line length 100.")
    assert "line length 88" in reason
    assert "the team knows it" in reason


def test_replacing_that_drops_a_detail_is_refused_once(plugin):
    plugin.remember("Format with black, line length 100")
    plugin.start(session="two")
    line = (
        "Format with ruff (black is no longer used) | replaces: format-with-black-line-length-100"
    )
    reason = plugin.remember(line)
    assert "line length 100" in reason
    assert len(reason) <= 600
    assert plugin.archive() == []
    plugin.remember(line)
    (path,) = plugin.rules()
    assert "ruff" in path.read_text()


def test_replacing_that_keeps_the_details_goes_at_once(plugin):
    plugin.remember("Format with black, line length 100")
    plugin.remember(
        "Format with ruff, line length 100 | replaces: format-with-black-line-length-100"
    )
    (path,) = plugin.rules()
    assert "ruff" in path.read_text()


def test_replacing_that_drops_a_place_is_refused_once(plugin):
    (plugin.project / "gen").mkdir()
    plugin.remember("We format with black and never format the generated files in gen/")
    (old,) = plugin.rules()
    reason = plugin.remember(f"Formatting is ruff, line length 100 | replaces: {old.stem}")
    assert "gen/" in reason
    assert plugin.archive() == []
