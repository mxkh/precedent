import hashlib
import os
import re

from precedent import lazy
from precedent.privacy import SKIPPED_FOLDERS
from precedent.store import RULES

PROJECT_FILES = ("CLAUDE.md", ".claude/CLAUDE.md", "CLAUDE.local.md", "AGENTS.md")
NAMES = {"CLAUDE.md", "CLAUDE.local.md", "AGENTS.md", "GEMINI.md"}
MAX_FOLDERS = 2000
MENTION = lazy.compile(r"claude|agents\.md|gemini\.md", re.IGNORECASE)


def relative(path, root):
    absolute = os.path.realpath(os.path.join(root, os.path.expanduser(path)))
    inside = absolute == root or absolute.startswith(root + os.sep)
    return os.path.relpath(absolute, root).replace(os.sep, "/") if inside else ""


def is_instruction_file(name):
    in_claude = name.startswith(".claude/") and name.endswith(".md")
    return os.path.basename(name) in NAMES or in_claude


def is_ours(name):
    return name.startswith((f"{RULES}/", ".claude/precedent/"))


def find(root):
    found = []
    for seen, (folder, folders, files) in enumerate(os.walk(root)):
        if seen >= MAX_FOLDERS:
            break
        folders[:] = sorted(name for name in folders if name not in SKIPPED_FOLDERS)
        for name in sorted(files):
            path = relative(os.path.join(folder, name), root)
            if is_instruction_file(path) and not is_ours(path):
                found.append(path)
    return found


def read(root, name):
    try:
        with open(os.path.join(root, name), "rb") as file:
            return file.read().decode("utf-8", "replace")
    except OSError:
        return ""


def lines(text):
    return [line.strip() for line in text.splitlines() if line.strip()]


def mark(line):
    return int(hashlib.sha256(line.strip().encode()).hexdigest()[:7], 16)


def snapshot(root):
    return {name: sorted({mark(line) for line in lines(read(root, name))}) for name in find(root)}


def added(root, before):
    found = {}
    for name in find(root):
        known = set(before.get(name, []))
        new = [mark(line) for line in lines(read(root, name)) if mark(line) not in known]
        if new:
            found[name] = new
    return found


def remove_lines(root, name, is_bad):
    path = os.path.join(root, name)
    try:
        with open(path, "rb") as file:
            raw = file.read().splitlines(keepends=True)
    except OSError:
        return 0
    kept = [line for line in raw if not is_bad(line.decode("utf-8", "replace"))]
    if len(kept) < len(raw):
        with open(path, "wb") as file:
            file.write(b"".join(kept))
    return len(raw) - len(kept)
