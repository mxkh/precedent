import json
import os
import re

from precedent import instructions, lazy
from precedent.ending import git
from precedent.store import MOMENTS, RULES

PATH = lazy.compile(r"(?<![\w:/.@*~-])(?:[\w.-]+/)*[\w-][\w.-]*\.[A-Za-z]\w{0,9}(?![\w/*.-]*[/*])")
URL = lazy.compile(r"\w+://\S+|(?<!\w)\.\./\S+")
SCRIPT = lazy.compile(r"\b(?:npm|pnpm|yarn|bun) run ([\w:.-]+)")
NOT_A_CLAIM = lazy.compile(
    r"\b(?:create|creates|generate|generates|make|makes|write|writes|put|output|produce|produces"
    r"|new|removed|deleted|gone|used to|no longer|old|renamed|moved)\b",
    re.IGNORECASE,
)
MOVING = lazy.compile(r"(?:^|[\s;&|(])(?:mv|rm|rename)\s")
MAX_MISSING = 8
SHOWN = 150
BUDGET = 700
OPENING = (
    "Some instructions of this project name what is no longer there. They mislead every session, "
    "so one sentence to the person, proposing the edit below, is worth it:"
)


def shorten(text):
    return text if len(text) <= SHOWN else f"{text[: SHOWN - 3].rstrip()}..."


def sources(call):
    for name in instructions.find(call.root):
        for line in instructions.lines(instructions.read(call.root, name)):
            yield name, os.path.dirname(name).removeprefix(".claude"), line
    for rule in call.store.active():
        folder = MOMENTS if rule.moment else RULES
        yield f"{folder}/{rule.id}.md", "", rule.text


def known_files(call):
    listed = git(call, "ls-files", "-co", "--exclude-standard")
    return [name for name in listed if os.path.lexists(os.path.join(call.root, name))]


def is_there(call, folder, name, present):
    places = {name, os.path.normpath(os.path.join(folder, name))}
    if any(os.path.lexists(os.path.join(call.root, place)) for place in places):
        return True
    return "/" not in name and any(os.path.basename(path) == name for path in present)


def deleted_path(call, folder, name):
    places = list(dict.fromkeys([os.path.normpath(os.path.join(folder, name)), name]))
    for place in places:
        if git(call, "ls-tree", "--name-only", "HEAD", "--", place):
            return place, ""
    specs = places if "/" in name else [*places, f":(glob)**/{name}"]
    wanted = ("--diff-filter=D", "--no-renames", "--name-only", "--format=%H")
    found = git(call, "log", "-1", *wanted, "--", *specs)
    names = [line for line in found[1:] if line]
    return (names[0], found[0]) if names else ("", "")


def new_path(call, old, commit, present):
    if commit:
        for line in git(call, "show", "-M", "--name-status", "--format=", commit):
            parts = line.split("\t")
            if len(parts) == 3 and parts[1] == old and parts[2] in present:
                return parts[2]
    else:
        tracked = set(git(call, "ls-tree", "-r", "--name-only", "HEAD"))
        fresh = [path for path in present if path not in tracked][:50]
        blob = git(call, "rev-parse", f"HEAD:{old}")
        hashes = git(call, "hash-object", "--", *fresh) if fresh else []
        same = [path for path, value in zip(fresh, hashes) if [value] == blob]
        if len(same) == 1:
            return same[0]
    named = [path for path in present if os.path.basename(path) == os.path.basename(old)]
    return named[0] if len(named) == 1 else ""


def scripts(call):
    try:
        with open(os.path.join(call.root, "package.json"), encoding="utf-8") as file:
            found = json.load(file).get("scripts")
    except (OSError, ValueError, AttributeError):
        return None
    return found if isinstance(found, dict) else {}


def script_is_gone(call, name):
    current = scripts(call)
    if current is None or name in current:
        return False
    return bool(git(call, "log", "-1", "--format=%h", f'-S"{name}":', "--", "package.json"))


def findings(call):
    present, seen, missing = None, list(call.state.get("stale_seen", [])), 0
    for name, folder, line in sources(call):
        if NOT_A_CLAIM.search(line) or instructions.mark(name + line) in seen:
            continue
        plain = URL.sub(" ", line)
        problem = ""
        for script in SCRIPT.findall(plain):
            if script_is_gone(call, script):
                problem = f"the script `{script}` is gone from package.json"
        for path in PATH.findall(plain):
            if os.path.lexists(os.path.join(call.root, path)):
                continue
            present = known_files(call) if present is None else present
            if is_there(call, folder, path, present) or missing >= MAX_MISSING:
                continue
            missing += 1
            old, commit = deleted_path(call, folder, path)
            if old:
                new = new_path(call, old, commit, present)
                change = f"was renamed to `{new}`" if new else "was deleted"
                problem = f"`{path}` {change}"
        if problem:
            seen.append(instructions.mark(name + line))
            call.state["stale_seen"] = seen
            yield f'- {name}, the line "{shorten(line)}": {problem}.'


def note(call, budget=BUDGET):
    text = ""
    for item in findings(call):
        longer = f"{text}\n{item}" if text else f"{OPENING}\n{item}"
        if len(longer) <= budget:
            text = longer
    return text


def after(call):
    if call.tool == "Bash" and MOVING.search(call.command):
        return note(call)
    return ""
