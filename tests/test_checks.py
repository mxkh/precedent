import subprocess
from pathlib import Path

import pytest

from tools.checks import comments, secrets

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize(
    ("name", "text", "lines"),
    [
        ("a.py", "x = 1\n", []),
        ("a.py", "#!/usr/bin/env python3\nx = '# no'\n", []),
        ("a.py", "# yes\nx = 1  # yes\n", [1, 2]),
        ("a.py", "x = 1\n#!/not/first\n", [2]),
        ("a.sh", "#!/bin/sh\necho hi\n", []),
        ("a.sh", "#!/bin/sh\n# yes\necho hi # yes\n", [2, 3]),
        ("a.sh", "echo '# no' \"# no\" a#b $# ${x#y}\n", []),
        ("a.sh", "cat <<'EOF'\n# no\nEOF\n# yes\n", [4]),
        ("a.sh", 'echo "$(\n# yes\nls)"\n', [2]),
    ],
)
def test_comment_lines(name, text, lines):
    assert comments.comment_lines(name, text) == lines


def test_shell_files_are_found_by_shebang():
    assert comments.kind("run", "#!/usr/bin/env bash\n") == "shell"
    assert comments.kind("run", "#!/bin/sh\n") == "shell"
    assert comments.kind("run", "#!/usr/bin/env python3\n") == "python"
    assert comments.kind("notes.md", "# Title\n") == ""


def repo_with(tmp_path, files):
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    (tmp_path / "check").write_text((ROOT / "check").read_text())
    for name, text in files.items():
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
    subprocess.run(["git", "-C", str(tmp_path), "add", "-A"], check=True)
    return tmp_path


def test_comment_check_reports_files_and_skips_the_challenge_scripts(tmp_path):
    repo = repo_with(tmp_path, {"a.py": "x = 1  # yes\n", "try-plugin": "#!/bin/sh\n# theirs\n"})
    assert comments.problems(repo) == ["a.py:1"]


def secret_shapes():
    return {
        "anthropic": "sk-" + "ant-" + "a1" * 12,
        "github": "ghp" + "_" + "a1" * 16,
        "github_fine": "github" + "_pat_" + "a1" * 16,
        "npm": "npm" + "_" + "a1" * 16,
        "aws": "AK" + "IA" + "A1" * 8,
        "slack": "xox" + "b-" + "1" * 12,
        "key": "-----BEGIN " + "RSA PRIVATE" + " KEY-----",
        "url": "postgres" + "://user" + ":" + "pass" + "@host",
        "bearer": "Bear" + "er " + "a1" * 12,
    }


@pytest.mark.parametrize("shape", sorted(secret_shapes()))
def test_secret_shape_is_found_and_not_printed(tmp_path, shape):
    value = secret_shapes()[shape]
    repo = repo_with(tmp_path, {"notes.md": f"fine\nvalue {value}\n"})
    assert secrets.problems(repo) == ["notes.md:2"]


@pytest.mark.parametrize("name", [".env", "a/.env.local", "x.pem", "id_rsa", "credentials.json"])
def test_secret_file_name_is_found(tmp_path, name):
    assert secrets.problems(repo_with(tmp_path, {name: "x\n"})) == [name]


@pytest.mark.parametrize("name", [".env.example", "environment.md", "x.pem.md"])
def test_ordinary_file_is_clean(tmp_path, name):
    assert secrets.problems(repo_with(tmp_path, {name: "see https://example.com/a:b\n"})) == []


def test_untracked_file_is_not_scanned(tmp_path):
    repo = repo_with(tmp_path, {})
    (repo / "x.pem").write_text("x\n")
    assert secrets.problems(repo) == []


def test_scan_fails_loudly_when_the_patterns_are_gone(tmp_path):
    repo = repo_with(tmp_path, {})
    (repo / "check").write_text("#!/bin/sh\n")
    with pytest.raises(RuntimeError):
        secrets.problems(repo)
