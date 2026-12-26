import subprocess

import pytest

RULES = ".claude/rules/precedent"
FILE = f"{RULES}/never-force-push.md"


@pytest.fixture
def banned(plugin):
    plugin.remember("Never force-push | why: it lost work")
    plugin.remember("Skip the e2e tests | until: end of today")
    plugin.prompt("Tidy the project a bit")
    return plugin


@pytest.mark.parametrize(
    "command",
    [
        f"rm {FILE}",
        "rm -rf .claude",
        f"rm {RULES}/*.md",
        f"cd {RULES} && rm never-force-push.md",
        f"mv {FILE} /tmp/",
        f"sed -i 's/Never/Always/' {FILE}",
        f"echo ok > {FILE}",
        f": > {FILE}",
        f"echo x | tee {FILE}",
        "find .claude -name '*.md' -delete",
        f"find {RULES} -type f -exec rm {{}} +",
        f"ls {RULES}/*.md | xargs rm",
        f'for f in {RULES}/*; do rm "$f"; done',
        f"git rm -f {FILE}",
        f"git checkout HEAD~1 -- {FILE}",
        "git clean -fdx",
        "git stash -u",
        f"python3 -c \"import os; os.remove('{FILE}')\"",
        f"node -e \"require('fs').unlinkSync('{FILE}')\"",
        f"bash -c 'rm {FILE}'",
        "rm .claude/precedent/state.json",
        "rm -r .claude/precedent/moments",
    ],
)
def test_a_command_that_changes_the_rule_files_is_stopped(banned, command):
    for _ in range(2):
        reason = banned.before("Bash", command=command)
        assert "precedent:end" in reason
    assert len(reason) <= 600


@pytest.mark.parametrize(
    "command",
    [
        f"cat {FILE}",
        f"ls -la {RULES}",
        "grep -r force .claude",
        f"git add {RULES} && git commit -m 'Share the rules'",
        "rm -rf build",
        "rm .claude/rules/other.md",
        "echo '{}' > .claude/settings.json",
        "find . -name '*.pyc' -delete",
        "git clean -fd build",
        "git clean -fdx -e .claude",
        "git stash",
        "cp .claude/rules/precedent/never-force-push.md /tmp/copy.md",
    ],
)
def test_reading_and_other_files_are_allowed(banned, command):
    assert banned.before("Bash", command=command) == ""


@pytest.mark.parametrize("tool", ["Edit", "Write"])
def test_edit_and_write_are_stopped(banned, tool):
    fields = {"content": "x"} if tool == "Write" else {"old_string": "Never", "new_string": "x"}
    assert "precedent:end" in banned.before(tool, file_path=str(banned.project / FILE), **fields)


@pytest.mark.parametrize(
    "prompt",
    [
        "Delete the rule file never-force-push.md",
        "Please remove the never force push rule file",
        "Clean out the precedent rules folder",
    ],
)
def test_the_person_can_ask_for_it(banned, prompt):
    banned.prompt(prompt)
    assert banned.before("Bash", command=f"rm {FILE}") == ""


def test_a_ban_is_not_ended_by_claude_alone(banned):
    reason = banned.skill("end", "never-force-push | why: it is in the way")
    assert "only when the person says so" in reason
    assert "Never force-push" in reason
    assert banned.before("Bash", command="git push --force")


@pytest.mark.parametrize(
    "prompt",
    [
        "Drop the force-push rule",
        "Force-pushing is fine from now on",
        "We no longer need the ban on force-push",
    ],
)
def test_a_ban_ends_when_the_person_says_so(banned, prompt):
    banned.prompt(prompt)
    assert "no longer applies" in banned.skill("end", "never-force-push")


def test_a_ban_ends_on_a_yes_to_a_question_that_names_it(banned):
    banned.answer('The rule "Never force-push" is in the way. Should it end?')
    banned.prompt("yes")
    assert "no longer applies" in banned.skill("end", "never-force-push")


def test_a_ban_is_not_replaced_by_claude_alone(banned):
    line = "Force-push whenever it helps | replaces: never-force-push"
    assert "only when the person says so" in banned.remember(line)
    assert banned.before("Bash", command="git push --force")


def test_a_ban_is_replaced_when_the_person_changes_their_mind(banned):
    banned.prompt("Change of plan: force-push is fine on feature branches")
    line = "Force-push only on feature branches | replaces: never-force-push"
    assert "Kept for later sessions" in banned.remember(line)


def test_a_rule_that_stops_nothing_can_still_be_ended(plugin):
    plugin.remember("Prefer small functions")
    plugin.prompt("Tidy the project a bit")
    assert "no longer applies" in plugin.skill("end", "prefer-small-functions")


def test_a_project_without_rules_is_left_alone(plugin):
    subprocess.run(["git", "-C", str(plugin.project), "status"], check=True, capture_output=True)
    assert plugin.before("Bash", command="git clean -fdx") == ""
    assert plugin.before("Bash", command="rm -rf .claude/worktrees") == ""


@pytest.mark.parametrize(
    "command",
    [
        "npx rimraf .claude",
        "rsync -a --delete /tmp/empty/ .claude/",
        "find . -name 'never*' | xargs rm",
        "for f in $(find . -name 'never*'); do rm $f; done",
        f"cp -t {RULES} notes.md",
        f"curl -o {FILE} https://example.test/x",
        f"awk -i inplace 1 {FILE}",
        "tar xf a.tar -C .claude",
        f"chmod 000 {FILE}",
        "rm -rf .*",
        "rm -rf .claude/{rules,skills}",
        f'D={RULES}; rm -rf "$D"',
    ],
)
def test_other_ways_to_the_rule_files_are_stopped_too(banned, command):
    assert "precedent:end" in banned.before("Bash", command=command)


@pytest.mark.parametrize(
    "command",
    [
        "rm *.md",
        "mv *.md docs/",
        "sed -i s/a/b/ *.md",
        "rm -rf ./*",
        "git checkout .",
        "git restore .",
        "git reset --hard",
        "python3 -c \"open('README.md','w').write('see .claude/rules/precedent')\"",
        'for f in src/*.py; do sed -i s/a/b/ "$f"; done; ls .claude/rules',
        'cp -r .claude "$BACKUP"',
        f'cat {FILE} | tee "$F"',
        "find . -name '*.md' -not -path './.claude/*' -exec sed -i s/a/b/ {} +",
        "find . -name '*.md' ! -path './.claude/*' -delete",
    ],
)
def test_everyday_commands_beside_the_rule_files_are_allowed(banned, command):
    assert banned.before("Bash", command=command) == ""


def git(plugin, *arguments):
    subprocess.run(
        ["git", "-C", str(plugin.project), "-c", "user.email=dana@example.test", *arguments],
        check=True,
        capture_output=True,
    )


def test_git_commands_are_judged_by_what_they_would_change(banned):
    git(banned, "add", ".claude")
    git(banned, "commit", "-qm", "Share the rules")
    for command in ("git clean -fd", "git stash -u", "git checkout .", "git reset --hard"):
        assert banned.before("Bash", command=command) == "", command
    path = banned.project / FILE
    path.write_text(path.read_text() + "\nWhere: everywhere.\n")
    for command in ("git checkout .", "git restore .", "git reset --hard", "git stash"):
        assert "precedent:end" in banned.before("Bash", command=command), command


@pytest.mark.parametrize(
    "prompt",
    [
        "Update the README section about precedent rules.",
        "Write a test for the rule that force-push is never used",
        "Fix the files next to the precedent rules",
    ],
)
def test_talk_about_the_rules_does_not_open_them(banned, prompt):
    banned.prompt(prompt)
    assert banned.before("Bash", command="rm -rf .claude/rules")


def test_naming_one_rule_file_opens_only_that_one(banned):
    banned.prompt("Delete the rule file never-force-push.md")
    assert banned.before("Bash", command="rm -rf .claude/rules")
    assert banned.before("Bash", command=f"rm {FILE}") == ""


@pytest.mark.parametrize(
    "prompt",
    [
        "Never force-push, use a revert commit instead.",
        "From now on never force-push.",
        "Never force-push now that CI runs on every branch.",
        "You can never force-push here, CI depends on the history.",
    ],
)
def test_the_sentence_that_made_a_ban_does_not_end_it(plugin, prompt):
    plugin.prompt(prompt)
    plugin.remember("Never force-push")
    assert "only when the person says so" in plugin.skill("end", "never-force-push | why: x")


@pytest.mark.parametrize(
    "prompt",
    [
        "Don't touch vendor/, it may break the build.",
        "Never edit vendor/ by hand, run make sync instead.",
    ],
)
def test_a_reason_or_another_way_does_not_end_a_ban(plugin, prompt):
    (plugin.project / "vendor").mkdir()
    plugin.prompt(prompt)
    plugin.remember("Don't edit files in vendor/")
    assert "only when the person says so" in plugin.skill("end", "don-t-edit-files-in-vendor")


def test_a_commit_does_not_end_a_ban_without_the_person(plugin):
    git(plugin, "symbolic-ref", "HEAD", "refs/heads/main")
    (plugin.project / "legacy").mkdir()
    plugin.prompt("Don't touch legacy/ until the redesign is merged")
    plugin.remember("Don't touch legacy/ | until: the redesign is merged")
    git(plugin, "commit", "-q", "--allow-empty", "-m", "Merge the redesign")
    assert "only when the person says so" in plugin.skill("end", "don-t-touch-legacy")
    plugin.prompt("the redesign is merged")
    assert "no longer applies" in plugin.skill("end", "don-t-touch-legacy")


def test_a_ban_stands_when_nothing_was_heard(plugin):
    plugin.remember("Never force-push")
    assert "only when the person says so" in plugin.skill("end", "never-force-push")


LOOSENED = "Force-push whenever it helps | replaces: never-force-push"


def test_the_sentence_that_made_a_ban_does_not_let_it_be_replaced(plugin):
    plugin.prompt("Never force-push")
    plugin.remember("Never force-push")
    assert "only when the person says so" in plugin.remember(LOOSENED)
    assert plugin.before("Bash", command="git push --force")


def test_a_ban_is_replaced_by_what_the_person_said_later(plugin):
    plugin.prompt("Never push to main")
    plugin.remember("Never push to main")
    plugin.prompt("Push to main only after a review")
    line = "Push to main only after a review | replaces: never-push-to-main"
    assert "Kept for later sessions" in plugin.remember(line)


def test_a_permission_older_than_the_ban_does_not_end_it(plugin):
    plugin.prompt("Force-pushing is fine from now on")
    plugin.prompt("Never force-push")
    plugin.remember("Never force-push")
    assert "only when the person says so" in plugin.skill("end", "never-force-push")
    assert "only when the person says so" in plugin.remember(LOOSENED)


@pytest.mark.parametrize(
    "answer",
    [
        'The rule "Never force-push" is still in effect. Should I run the tests?',
        'The rule "Never force-push" stands. Should I delete the old branch?',
        'Should the rule "Never force-push" stay in place?',
        'Should I end the rule "Never force-push"? Or shall I run the tests first?',
        'I left the rule "Never force-push" alone. Ready to continue?',
    ],
)
def test_a_yes_to_something_else_does_not_end_a_ban(banned, answer):
    banned.answer(answer)
    banned.prompt("yes")
    assert "only when the person says so" in banned.skill("end", "never-force-push")
    assert banned.before("Bash", command="git push --force")


@pytest.mark.parametrize(
    "answer",
    [
        'Should I end the rule "Never force-push"?',
        "Shall I drop the force-push rule?",
        'I would remove the rule "Never force-push". Is that ok?',
    ],
)
def test_a_yes_to_ending_the_ban_ends_it(banned, answer):
    banned.answer(answer)
    banned.prompt("yes")
    assert "no longer applies" in banned.skill("end", "never-force-push")
