import fnmatch
import os
import re

from precedent import ending, lazy, lifting, said
from precedent.call import WRITES
from precedent.shell import simple_commands
from precedent.store import RULES
from precedent.writes import WRITING_CODE, in_folders, plain, raw_paths, unpacked

OWN = ".claude/precedent"
FOLDERS = (RULES, OWN)
MENTION = lazy.compile(r"\.claude(?:/(?:rules|precedent)\b|/?(?=[\s'\"`;)*]|$))|precedent/")
REMOVERS = {"rm", "rmdir", "unlink", "shred", "trash", "srm", "mv", "truncate", "rimraf"}
CHANGERS = REMOVERS | {"tee", "cp", "sed", "gsed", "perl", "ruby", "touch", "dd", "install"}
CODE_CHANGES = lazy.compile(
    rf"{WRITING_CODE.pattern}|\bunlink\b|\brm(?:Sync|dir|tree)?\b|\brename|\btruncate|\bremove"
    r"|writeFileSync|File\.delete|file_put_contents|\bopen\b[^;]*['\"][>+]"
)
IN_PLACE = {"sed", "gsed", "perl", "ruby"}
RUNNERS = {"python", "python3", "node", "perl", "ruby", "php", "deno", "bun", "osascript"}
OPENED = lazy.compile(
    r"\bopen\(\s*(['\"])(?P<path>[^'\"]+)\1\s*,\s*['\"][wax]b?\+?['\"][^)]*\)"
    r"(?:\s*\.write\(\s*(?:'[^']*'|\"[^\"]*\")\s*\))?"
)
OBJECT = lazy.compile(
    r"\bprecedent(?:'s)?\s+(?:rules?\s+)?(?:files?|folders?|archive|state)\b"
    r"|\.claude/(?:rules/)?precedent\b",
    re.IGNORECASE,
)
KEEPS = lazy.compile(r"\b(?:don'?t|do not|leave|keep)\b", re.IGNORECASE)
FILE_WORDS = lazy.compile(r"\b(?:rules?|files?|folders?|archive|state)\b", re.IGNORECASE)
REFUSED = (
    "Nothing was {}: the files under {} hold the rules people agreed on, and only the plugin "
    "changes them. When the person says a rule is over, the skill precedent:end ends it, and "
    "precedent:remember replaces one. If the person wants this file itself changed, they say so "
    "naming the rule or the folder."
)
NOT_THEIRS = (
    "The rule `{}` stops an action, so it ends or changes only when the person says so. Nothing in "
    'their messages does yet. One question to them that names it settles it: "{}"'
)


def held_files(root):
    found = []
    for folder in FOLDERS:
        for place, _, files in os.walk(os.path.join(root, folder)):
            found += [
                os.path.relpath(os.path.join(place, name), root).replace(os.sep, "/")
                for name in files
            ]
    return found


def is_held(path):
    return any(path == folder or path.startswith(f"{folder}/") for folder in FOLDERS)


def is_above(path):
    return path == "." or any(folder.startswith(f"{path}/") for folder in FOLDERS)


def placed(path, folder, root):
    full = os.path.normpath(os.path.join(folder, os.path.expanduser(path)))
    real = os.path.join(os.path.realpath(os.path.dirname(full)), os.path.basename(full))
    return os.path.relpath(real, root).replace(os.sep, "/")


def expanded(path):
    match = re.search(r"\{([^{}]*,[^{}]*)\}", path)
    if not match:
        return [path]
    ends = [path[: match.start()] + part + path[match.end() :] for part in match[1].split(",")]
    return [found for end in ends for found in expanded(end)]


def shell_matches(place, pattern):
    parts, wanted = place.split("/"), pattern.split("/")
    return len(parts) == len(wanted) and all(
        fnmatch.fnmatchcase(part, want) and (want.startswith(".") or not part.startswith("."))
        for part, want in zip(parts, wanted)
    )


def reaches(path, deleting, files):
    places = [*files, *FOLDERS, ".claude/rules", ".claude"]
    for one in expanded(path):
        if is_held(one) or (deleting and is_above(one)):
            return True
        if re.search(r"[*?\[]", one) and any(
            shell_matches(at, one) and (deleting or is_held(at)) for at in places
        ):
            return True
    return False


def shell_value(text, name):
    found = re.findall(
        rf"\bfor\s+{name}\s+in\s+(\$\([^)]*\)|[^;\n]+)"
        rf"|(?<![\w$]){name}=(\$\([^)]*\)|\"[^\"]*\"|'[^']*'|[^\s;&|]+)",
        text,
    )
    return " ".join(part for pair in found for part in pair if part)


def may_be_held(path, deleting, text, places):
    cwd, root, files = places
    if MENTION.search(path):
        return True
    names = re.findall(r"\$\{?(\w+)", path)
    given = [shell_value(text, name) for name in names]
    if not any(given):
        return deleting and bool(MENTION.search(text))
    return any(
        MENTION.search(one)
        or any(
            command.name == "find" and find_reaches(command, folder, root, files, True)
            for command, folder in in_folders(simple_commands(one.strip('$()"')), cwd)
        )
        for one in given
    )


def find_reaches(command, folder, root, files, feeds=False):
    given = command.words[1:]
    runs = {given[at + 1] for at, word in enumerate(given[:-1]) if word.startswith("-exec")}
    acts = "-delete" in given or any(os.path.basename(word) in CHANGERS for word in runs)
    if not (acts or feeds):
        return False
    starts = []
    for word in given:
        if word.startswith(("-", "!", "(")):
            break
        starts.append(word)
    names, spared = [], []
    for at, word in enumerate(given[:-1]):
        if word in ("-name", "-iname", "-path", "-wholename"):
            (spared if at and given[at - 1] in ("-not", "!") else names).append(given[at + 1])
    for start in starts or ["."]:
        place = placed(start, folder, root)
        inside = [file for file in files if place in (".", file) or file.startswith(f"{place}/")]
        if is_held(place) and not names and not spared:
            return True
        for file in inside:
            shown = (os.path.basename(file), f"./{file}", file)
            if any(fnmatch.fnmatch(one, name) for name in spared for one in shown):
                continue
            if not names or any(fnmatch.fnmatch(one, name) for name in names for one in shown):
                return True
    return False


def git_state(root):
    rows = ending.git_at(root, "status", "--porcelain", "-uall", "--ignored", "--", *FOLDERS)
    changed = [row[3:].strip('"') for row in rows if row[:2] not in ("??", "!!")]
    loose = [row[3:].strip('"') for row in rows if row[:2] == "??"]
    ignored = [row[3:].strip('"') for row in rows if row[:2] == "!!"]
    return changed, loose, ignored


def git_matches(path, files):
    return any(
        path in (".", file) or file.startswith(f"{path}/") or fnmatch.fnmatch(file, path)
        for file in files
    )


def git_reaches(command, folder, root, files):
    given = command.words[1:]
    while given and given[0].startswith("-"):
        given = given[2 if given[0] in ("-C", "-c") else 1 :]
    if not given or not files:
        return False
    verb, rest = given[0], given[1:]
    flags = "".join(word[1:] for word in rest if re.fullmatch(r"-[a-zA-Z]+", word))
    named = [placed(word, folder, root) for word in plain(rest)]
    if verb in ("rm", "mv", "checkout", "restore") and any(map(is_held, named)):
        return not (verb == "restore" and "--staged" in rest and "--worktree" not in rest)
    if verb in ("rm", "mv"):
        return any(git_matches(path, files) for path in named)
    if verb not in ("checkout", "restore", "reset", "clean", "stash"):
        return False
    changed, loose, ignored = git_state(root)
    if verb == "restore" and "--staged" in rest and "--worktree" not in rest:
        return False
    if verb in ("checkout", "restore"):
        from_elsewhere = ("--" in rest and rest.index("--") > 0) or "--source" in " ".join(rest)
        reached = files if from_elsewhere else changed
        forced = verb == "checkout" and ("f" in flags or "--force" in rest) and bool(changed)
        return forced or any(git_matches(path, reached) for path in named)
    if verb == "reset":
        return "--hard" in rest and bool(changed)
    if verb == "stash":
        with_loose = "u" in flags or "a" in flags or "--include-untracked" in rest
        starts = plain(rest)[:1] in ([], ["push"], ["save"])
        return starts and bool(changed or (with_loose and loose))
    if ("f" not in flags and "--force" not in rest) or "n" in flags or "--dry-run" in rest:
        return False
    if any(".claude" in word for word in rest if word.startswith("-")) or (
        "-e" in rest and ".claude" in rest[rest.index("-e") + 1]
    ):
        return False
    reached = [*loose, *(ignored if "x" in flags.casefold() else [])]
    return any(git_matches(path, reached) for path in named or ["."])


def code_changes(code):
    def drop(match):
        return match[0] if MENTION.search(match["path"]) else " "

    left = OPENED.sub(drop, code)
    return bool(CODE_CHANGES.search(left)) and bool(MENTION.search(left))


def command_reaches(text, cwd, root):
    files = held_files(root)
    named = bool(MENTION.search(text))
    finds = False
    for command, folder in in_folders(simple_commands(text), cwd):
        name, words = unpacked(command.name, command.words[1:])
        paths = raw_paths(command)
        if name in ("chmod", "chown", "chflags"):
            paths += [(path, False) for path in plain(words)[1:]]
        for path, removes in paths:
            deleting = removes or name in ("tar", "unzip")
            if "$" in path or path == "{}":
                if (
                    path != "{}"
                    and name in CHANGERS
                    and may_be_held(path, deleting or name in IN_PLACE, text, (cwd, root, files))
                ):
                    return True
                continue
            if name != "git" and reaches(placed(path, folder, root), deleting, files):
                return True
        if name == "find" and find_reaches(command, folder, root, files):
            return True
        finds = finds or (name == "find" and find_reaches(command, folder, root, files, True))
        if name == "git" and git_reaches(command, folder, root, files):
            return True
        if name in CHANGERS and "xargs" in command.via and (named or finds):
            return True
        if name in RUNNERS:
            here = placed(".", folder, root)
            code = " ".join([*command.words[1:], *command.heredocs])
            if code_changes(code) or (CODE_CHANGES.search(code) and is_held(here)):
                return True
    return False


def allowed_by_person(call):
    prompt = next(
        iter(reversed(list(said.prompts(str(call.payload.get("transcript_path") or ""))))), ""
    )
    target = call.command or call.target
    for sentence in said.sentences(prompt):
        changes = lifting.WRITES.search(sentence)
        if KEEPS.search(sentence) or not changes:
            continue
        whole = OBJECT.search(sentence, changes.end())
        if whole and len(sentence[changes.end() : whole.start()].split()) <= 3:
            return True
        if FILE_WORDS.search(sentence) and any(
            rule.id in target and lifting.names_rule(rule, sentence)
            for rule in [*call.store.stored(), *call.store.archived()]
        ):
            return True
    return False


def before(call):
    if call.tool in WRITES:
        reached = bool(call.target) and is_held(call.target)
    else:
        reached = bool(call.command) and command_reaches(call.command, call.cwd, call.root)
    if not reached or allowed_by_person(call):
        return None
    done = "run" if call.command else "written"
    return call.deny(REFUSED.format(done, " and ".join(FOLDERS)))


def unasked(call, rule):
    if not rule.ban or lifting.person_ended(call, rule):
        return ""
    return NOT_THEIRS.format(rule.id, rule.text)
