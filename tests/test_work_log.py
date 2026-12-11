import os

import pytest

from tools.guards.work_log import reason

SECTION = "<work-log>\nKeep a work log.\n</work-log>\n"
OLD = ".worklog/2026-01-01T000000Z-old.md"
NEW = ".worklog/2026-02-02T000000Z-new.md"


@pytest.fixture
def project(tmp_path):
    root = tmp_path / "repo"
    (root / ".worklog").mkdir(parents=True)
    (root / "tools").mkdir()
    (root / "tools/a.md").write_text("a\n")
    (root / OLD).write_text("old entry\n")
    (root / ".worklog/README.md").write_text("about\n")
    (root / "CLAUDE.md").write_text(f"# Repo\n\nIntro.\n\n{SECTION}")
    return root


def ask(project, tool, cwd=None, **tool_input):
    return reason(tool, tool_input, str(cwd or project), str(project))


def edit(project, path, old, new, **extra):
    target = path if os.path.isabs(path) else str(project / path)
    return ask(project, "Edit", file_path=target, old_string=old, new_string=new, **extra)


def write(project, path, content):
    return ask(project, "Write", file_path=str(project / path), content=content)


def bash(project, command, cwd=None):
    return ask(project, "Bash", cwd, command=command)


@pytest.mark.parametrize(
    ("old", "new"),
    [
        ("Keep a work log.", "Skip the work log."),
        ("<work-log>", ""),
        ("</work-log>", "Extra.\n</work-log>"),
        ("Intro.\n\n<work-log>", "Intro.\n\n<other>"),
        ("Intro.", "<work-log>fake</work-log>"),
        (f"Intro.\n\n{SECTION}", "Intro.\n"),
    ],
)
def test_edit_of_the_work_log_section_is_denied(project, old, new):
    message = edit(project, "CLAUDE.md", old, new)
    assert "work-log" in message
    assert "Why:" in message


def test_replace_all_that_reaches_the_section_is_denied(project):
    (project / "CLAUDE.md").write_text(f"log\n\n{SECTION}")
    assert edit(project, "CLAUDE.md", "log", "diary", replace_all=True)


def test_edit_through_another_spelling_of_the_path_is_denied(project):
    assert edit(project, "tools/../CLAUDE.md", "Keep", "Skip")
    (project / "alias.md").symlink_to(project / "CLAUDE.md")
    assert edit(project, "alias.md", "Keep", "Skip")


@pytest.mark.parametrize(
    ("old", "new"),
    [
        ("Intro.", "New intro."),
        ("<work-log>", "## How we work\n\n- English\n\n<work-log>"),
        ("not in the file", "anything"),
    ],
)
def test_edit_outside_the_section_is_allowed(project, old, new):
    assert edit(project, "CLAUDE.md", old, new) == ""


def test_edit_of_another_file_is_allowed(project):
    assert edit(project, "tools/a.md", "a", "<work-log>") == ""


def test_edit_of_a_claude_file_elsewhere_is_allowed(project):
    (project / "tools/CLAUDE.md").write_text(SECTION)
    assert edit(project, "tools/CLAUDE.md", "Keep", "Skip") == ""


def test_write_that_drops_or_changes_the_section_is_denied(project):
    assert write(project, "CLAUDE.md", "# Repo\n")
    assert write(project, "CLAUDE.md", f"# Repo\n\n{SECTION.replace('Keep', 'Skip')}")


def test_write_that_keeps_the_section_is_allowed(project):
    assert write(project, "CLAUDE.md", f"# New\n\n{SECTION}") == ""


@pytest.mark.parametrize("path", [OLD, ".worklog/README.md", "tools/../" + OLD])
def test_edit_or_write_of_an_existing_entry_is_denied(project, path):
    assert "Why:" in edit(project, path, "old", "new")
    assert "append-only" in write(project, path, "new")


def test_write_of_a_new_entry_is_allowed(project):
    assert write(project, NEW, "new") == ""


def test_write_elsewhere_is_allowed(project):
    assert write(project, "tools/new.md", "new") == ""


@pytest.mark.parametrize(
    "command",
    [
        f"echo x > {OLD}",
        f"echo x >> {OLD}",
        f"echo x >| {OLD}",
        f"echo x &> {OLD}",
        f"echo x > '{OLD}'",
        f"echo x > ./tools/../{OLD}",
        f"cat > {OLD} <<'EOF'\nx\nEOF",
        f"rm {OLD}",
        f"rm -f -- {OLD}",
        "rm -rf .worklog",
        "rm -rf .worklog/",
        "rm .worklog/*",
        "rm .worklog/2026*",
        "rm .worklog/{2026-01-01T000000Z-old,x}.md",
        "rm -rf .",
        "rm -rf ../repo",
        f"unlink {OLD}",
        f"mv {OLD} tools/",
        f"mv {OLD} {NEW}",
        "mv .worklog elsewhere",
        f"mv tools/a.md {OLD}",
        f"cp tools/a.md {OLD}",
        f"cp -f tools/a.md {OLD}",
        f"cp tools/README.md tools/a.md .worklog/; cp tools/a.md {OLD}",
        "cp tools/README.md .worklog/",
        "cp -t .worklog tools/README.md",
        f"ln -sf tools/a.md {OLD}",
        f"echo x | tee {OLD}",
        f"echo x | tee -a {OLD}",
        f"sed -i '' 's/a/b/' {OLD}",
        f"sed -i.bak s/a/b/ {OLD}",
        f"sed -Ei s/a/b/ {OLD}",
        f"sed --in-place s/a/b/ {OLD}",
        f"perl -pi -e s/a/b/ {OLD}",
        f"truncate -s 0 {OLD}",
        f"dd if=/dev/null of={OLD}",
        f"somefmt --write {OLD}",
        f"git rm {OLD}",
        f"git rm --cached {OLD}",
        f"git mv {OLD} {NEW}",
        f"git checkout HEAD~1 -- {OLD}",
        f"git restore {OLD}",
        "git restore .worklog",
        "git clean -fd",
        "git clean -fd .worklog",
        "git stash -u",
        "git stash push --include-untracked",
        "cd .worklog && rm 2026-01-01T000000Z-old.md",
        f"cd tools && rm ../{OLD}",
        'for f in .worklog/*.md; do rm "$f"; done',
        "for f in .worklog/*.md; do sed -i s/a/b/ $f; done",
        "for f in .worklog/*.md; do echo x >> ${f}; done",
        f"if true; then rm {OLD}; fi",
        f"f={OLD}; rm $f",
        f"F={OLD}\ncat > \"$F\" <<'EOF'\nx\nEOF",
        "ls .worklog/*.md | xargs rm",
        'ls .worklog/*.md | while read f; do rm "$f"; done',
        "find .worklog -delete",
        "find .worklog -name '*.md' -delete",
        "find .worklog -type f -exec rm {} \\;",
        "find . -name '*.md' -delete",
        "find . -not -name '*.py' -delete",
        f"bash -c 'rm {OLD}'",
        f"python3 -c \"open('{OLD}', 'w').write('x')\"",
        f"python3 - <<'EOF'\nimport os\nos.remove('{OLD}')\nEOF",
        "python3 - <<'EOF'\nimport os\nfor p in os.scandir('.worklog'): os.remove(p)\nEOF",
    ],
)
def test_bash_change_to_an_existing_entry_is_denied(project, command):
    (project / "tools/README.md").write_text("x\n")
    message = bash(project, command)
    assert "append-only" in message
    assert "Why:" in message


@pytest.mark.parametrize(
    "command",
    [
        "echo x > CLAUDE.md",
        "echo x >> CLAUDE.md",
        "sed -i '' 's/Keep/Skip/' CLAUDE.md",
        "perl -pi -e s/a/b/ CLAUDE.md",
        "rm CLAUDE.md",
        "mv CLAUDE.md tools/",
        "cp tools/a.md CLAUDE.md",
        "echo x | tee CLAUDE.md",
        "git rm CLAUDE.md",
        "git checkout HEAD~1 -- CLAUDE.md",
        "git restore CLAUDE.md",
        "prettier -w CLAUDE.md",
        "for f in CLAUDE.md; do echo x > $f; done",
        "if true; then echo x > CLAUDE.md; fi",
        "python3 -c \"open('CLAUDE.md', 'w')\"",
        "cd tools && echo x > ../CLAUDE.md",
    ],
)
def test_bash_change_to_the_instructions_is_denied(project, command):
    message = bash(project, command)
    assert "work-log" in message
    assert "Edit tool" in message


@pytest.mark.parametrize(
    "command",
    [
        f"echo x > {NEW}",
        f"cat > {NEW} <<'EOF'\nrm {OLD}; don't (x) > {OLD}\nEOF",
        f"cp tools/a.md {NEW}",
        "cp tools/a.md .worklog/",
        f"mv tools/a.md {NEW}",
        f"echo x | tee {NEW}",
        f"touch {NEW}",
        "cat > \".worklog/$(date -u +%Y-%m-%dT%H%M%SZ)-x.md\" <<'EOF'\nx\nEOF",
        "f=.worklog/$(date -u +%Y-%m-%dT%H%M%SZ)-x.md; cat > \"$f\" <<'EOF'\nx\nEOF",
        "t=$(date -u +%Y-%m-%dT%H%M%SZ)\ncat > .worklog/$t-x.md <<'EOF'\nx\nEOF\nls .worklog",
        f"python3 -c \"open('{NEW}', 'w').write('x')\"",
        "mkdir -p .worklog",
    ],
)
def test_bash_adding_a_new_entry_is_allowed(project, command):
    assert bash(project, command) == ""


@pytest.mark.parametrize(
    "command",
    [
        f"cat {OLD}",
        f"cat < {OLD}",
        f"cat {OLD} 2>/dev/null",
        f"cat {OLD} > tools/copy.md",
        f"cp {OLD} tools/",
        "cp CLAUDE.md tools/copy.md",
        "ls -la .worklog",
        "ls .worklog | tail -1",
        f"head -5 {OLD} CLAUDE.md",
        "grep -rn x .worklog CLAUDE.md",
        "wc -l .worklog/*.md",
        f"sed -n 1,5p {OLD}",
        "sed -n 1,5p CLAUDE.md",
        "awk '{print $1}' CLAUDE.md",
        "diff CLAUDE.md tools/a.md",
        "find .worklog -type f",
        "find . -name '*.pyc' -delete",
        "find . -name __pycache__ -exec rm -rf {} +",
        "find .worklog -type f -exec cat {} \\;",
        "ls .worklog/*.md | xargs wc -l",
        'for f in .worklog/*.md; do cat "$f"; done',
        "if [ -f CLAUDE.md ]; then cat CLAUDE.md; fi",
        "python3 -c \"print(open('CLAUDE.md').read())\"",
        "git add .worklog CLAUDE.md",
        "git add -A",
        "git status",
        "git diff CLAUDE.md",
        "git log -- .worklog",
        "git show HEAD:CLAUDE.md",
        f"git commit -m 'Add {OLD}'",
        "git commit -m 'rm .worklog/*; echo x > CLAUDE.md'",
        "git checkout main",
        "git clean -n",
        "git clean -fd tools",
        "git stash list",
        f"echo 'rm {OLD}'",
        "rm -rf .venv tools/__pycache__",
        "rm tools/a.md",
        "echo x > tools/a.md",
        "echo x > tools/CLAUDE.md",
        "sed -i '' s/a/b/ tools/a.md",
        "mv tools/a.md tools/b.md",
        "rm -rf /nonexistent/elsewhere",
        "make verify",
        "./check",
        "",
    ],
)
def test_bash_reading_or_working_elsewhere_is_allowed(project, command):
    assert bash(project, command) == ""


def test_bash_paths_are_read_from_the_current_folder(project):
    name = os.path.basename(OLD)
    assert bash(project, f"rm {name}", cwd=project / ".worklog")
    assert bash(project, f"rm {name}", cwd=project / "tools") == ""


def test_bash_absolute_path_is_denied(project):
    assert bash(project, f"rm {project / OLD}")


def test_other_tools_are_ignored(project):
    assert ask(project, "Read", file_path=str(project / OLD)) == ""
