import pytest

from tools.guards.git_history import reason

REWRITES = [
    "git rebase main",
    "git rebase -i HEAD~2",
    "git pull --rebase",
    "git pull --rebase=interactive",
    "git pull -r",
    "git commit --amend",
    "git commit --amend --no-edit",
    "git commit --ame",
    "git commit -a --amend -m x",
    "git reset --hard",
    "git reset --hard HEAD~1",
    "git reset HEAD~1 --hard",
    "git push --force",
    "git push -f origin main",
    "git push origin main -f",
    "git push -uf origin main",
    "git push --force-with-lease",
    "git push --force-with-lease=main origin main",
    "git push --force-if-includes",
    "git push origin +main",
    "git push origin +main:main",
    "git push --mirror",
    "git filter-branch --tree-filter true HEAD",
    "git filter-repo --path x",
    "git-filter-repo --path x",
    "git update-ref -d refs/heads/topic",
    "git update-ref --no-deref -d refs/heads/topic",
]

PLACEMENTS = [
    "{}",
    "cd sub && {}",
    "true; {}",
    "false || {}",
    "echo hi | {}",
    "{} &",
    "! {}",
    "time {}",
    "A=1 B=2 {}",
    "env A=1 {}",
    "command {}",
    "sudo -u me {}",
    "nohup {}",
    "timeout 5 {}",
    "echo x | xargs -n 1 {}",
    "for i in 1 2; do {}; done",
    "for i in 1 2\ndo\n  {}\ndone",
    "while true; do {}; done",
    "until false; do {}; done",
    "if true; then {}; fi",
    "if {}; then echo ok; fi",
    "if false; then :; else {}; fi",
    "if false; then :; elif {}; then :; fi",
    "case x in x) {} ;; esac",
    "f() {{ {}; }}; f",
    "( {} )",
    "{{ {}; }}",
    "echo $({})",
    'echo "result: $({})"',
    "echo `{}`",
    "cat <({})",
    "bash -c '{}'",
    'sh -lc "{}"',
    "eval '{}'",
    "bash <<'EOF'\n{}\nEOF",
    "cat <<EOF\n$({})\nEOF",
    "cat <<'EOF'\ndon't\nEOF\n{}",
    "find . -maxdepth 0 -exec {} \\;",
    "for i in 1; do if true; then ( {} ); fi; done",
]

SPELLINGS = [
    "git -C sub rebase main",
    "git -c user.name=x rebase main",
    "git --git-dir=.git --no-pager rebase main",
    "git --git-dir .git rebase main",
    "/usr/bin/git rebase main",
    "'git' \"rebase\" main",
    "g\\it rebase main",
    "git \\\n  rebase main",
    "git -c pull.rebase=true pull",
]

ALLOWED = [
    "git status",
    "git log --grep=rebase",
    "git log --oneline -5",
    "git commit -m 'x'",
    "git commit -am 'x'",
    'git commit -m "Explain why git rebase and push --force are denied"',
    "git commit -m --amend-is-denied",
    "git commit -m --amend",
    "git commit -F- <<'EOF'\nDeny it; git push --force isn't ok (really)\nEOF",
    "git reset HEAD file.txt",
    "git reset",
    "git push",
    "git push -u origin main",
    "git push --follow-tags origin main",
    "git push -o force origin main",
    "git pull",
    "git pull --ff-only",
    "git pull --no-rebase",
    "git pull --rebase=false",
    "git update-ref refs/heads/topic HEAD",
    "git checkout -b rebase",
    "git branch --force-create-nothing",
    "git config pull.rebase false",
    "echo 'git rebase main'",
    "echo git rebase main",
    "grep -rn 'git reset --hard' .",
    "cat > notes.md <<'EOF'\ngit rebase main\nEOF",
    "ls # git rebase main",
    "for f in a b; do git add $f; done",
    "if git diff --quiet; then echo clean; fi",
    "python3 -m pytest -k 'rebase and force'",
    "",
]


@pytest.mark.parametrize("command", REWRITES)
def test_rewriting_command_is_denied(command):
    message = reason(command, ".")
    assert "history" in message
    assert "Why:" in message


@pytest.mark.parametrize("placement", PLACEMENTS)
@pytest.mark.parametrize("command", ["git rebase main", "git push --force"])
def test_rewriting_command_is_denied_wherever_it_runs(placement, command):
    assert "history" in reason(placement.format(command), ".")


@pytest.mark.parametrize("placement", PLACEMENTS)
def test_harmless_command_is_allowed_wherever_it_runs(placement):
    assert reason(placement.format("git status"), ".") == ""


@pytest.mark.parametrize("command", SPELLINGS)
def test_rewriting_command_is_denied_however_it_is_spelled(command):
    assert "history" in reason(command, ".")


@pytest.mark.parametrize("command", ALLOWED)
def test_other_command_is_allowed(command):
    assert reason(command, ".") == ""


AI_TRAILER = "Co-Authored-By: Claude <noreply@anthropic.com>"


@pytest.mark.parametrize(
    "command",
    [
        f'git commit -m "Add x\n\n{AI_TRAILER}"',
        f"git commit -m x -m '{AI_TRAILER}'",
        f"git commit -m x -m '{AI_TRAILER.lower()}'",
        f"git commit --message='x\n\n{AI_TRAILER}'",
        f"git commit --trailer '{AI_TRAILER}'",
        "git commit -m x --trailer 'Co-authored-by=Copilot <c@example.com>'",
        "git commit -m 'x\n\nCo-authored-by: Cursor Agent <a@example.com>'",
        "git commit -m 'x\n\nCo-authored-by: GPT-5 <a@example.com>'",
        f"git commit -m \"$(cat <<'EOF'\nAdd x, don't stop\n\n{AI_TRAILER}\nEOF\n)\"",
        f"git commit -F - <<'EOF'\nAdd x\n\n{AI_TRAILER}\nEOF",
        f"printf 'x\\n\\n{AI_TRAILER}' > msg.txt && git commit -F msg.txt",
        f"M='{AI_TRAILER}'; git commit -m \"$M\"",
        f"git merge topic -m '{AI_TRAILER}'",
        f"if true; then git commit -m '{AI_TRAILER}'; fi",
    ],
)
def test_ai_co_author_trailer_is_denied(command):
    message = reason(command, ".")
    assert "co-author" in message
    assert "Why:" in message


@pytest.mark.parametrize("flag", ["-F msg.txt", "-Fmsg.txt", "--file msg.txt", "--file=msg.txt"])
def test_ai_co_author_trailer_in_a_message_file_is_denied(tmp_path, flag):
    (tmp_path / "msg.txt").write_text(f"Add x\n\n{AI_TRAILER}\n")
    assert "co-author" in reason(f"git commit {flag}", str(tmp_path))


def test_clean_message_file_is_allowed(tmp_path):
    (tmp_path / "msg.txt").write_text("Add x\n")
    assert reason("git commit -F msg.txt", str(tmp_path)) == ""


@pytest.mark.parametrize(
    "command",
    [
        "git commit -m 'x\n\nCo-authored-by: Jane Doe <jane@example.com>'",
        "git commit -m 'Deny the AI co-author trailer'",
        f"git log --grep='{AI_TRAILER}'",
        f"echo '{AI_TRAILER}'",
    ],
)
def test_other_mention_of_co_authors_is_allowed(command):
    assert reason(command, ".") == ""
