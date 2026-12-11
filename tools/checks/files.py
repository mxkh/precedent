import subprocess
from pathlib import Path


def tracked(root):
    listed = subprocess.run(
        ["git", "-C", str(root), "ls-files", "-z"], capture_output=True, text=True, check=True
    ).stdout
    for name in filter(None, listed.split("\0")):
        path = Path(root, name)
        if path.is_file():
            yield name, path.read_text(encoding="utf-8", errors="replace")


def report(rule, problems):
    for problem in problems:
        print(f"{rule}: {problem}")
    return 1 if problems else 0
