import os
import re

from precedent import derive, lazy, paths, shapes, topics, words
from precedent.shell import simple_commands
from precedent.writes import in_folders, written_paths

NEGATIVE = lazy.compile(
    r"\b(?:never|don'?t|do not|must not|mustn'?t|should(?:n'?t| not)|can'?t|cannot|no ?one|nobody"
    r"|avoid|stop|not|no more|instead of|rather than)\b",
    re.IGNORECASE,
)
PROHIBITION = lazy.compile(
    r"\b(?:never|don'?t|do not|must not|mustn'?t|shouldn'?t|should not|no ?one|nobody|avoid|stop"
    r"|off[- ]limits|leave .+ alone|hands off|not)\b",
    re.IGNORECASE,
)
CLAUSE_END = lazy.compile(
    rf",|;|\.(?:\s|$)|{words.DASH_BREAK}"
    r"|\s+(?:because|until|but|instead(?! of)|and "
    r"(?:use|add|edit|run|never|don't)|use|since|so)\b",
    re.IGNORECASE,
)
CONDITION = lazy.compile(
    r"\b(?:unless|without|except|before|after|when|if|only|while|until you)\b", re.IGNORECASE
)
EDIT = lazy.compile(
    r"\b(?:edit|touch|change|modif|updat|rewrit|alter|overwrit|writ|add(?:ing)? (?:anything )?to"
    r"|mess with|go into)\w*\b",
    re.IGNORECASE,
)
DELETE = lazy.compile(r"\b(?:delet|remov)\w*\b", re.IGNORECASE)
RUN = lazy.compile(r"\b(?:run|execut|call|invok|us)(?:e|es|ing|ning|s)?\b\s*(.*)", re.IGNORECASE)
TAKE = lazy.compile(
    r"\b(?:use|using|add|adding|import|importing|install|installing|require)\s+`?"
    r"(?P<name>[a-z@][\w./@-]*)`?\s*(?:$|\b(?:here|ever|again|any ?more|in|for|anywhere|please)\b)",
    re.IGNORECASE,
)
FORCE_PUSH = lazy.compile(r"\bforce[- ]?push", re.IGNORECASE)
TO_BRANCH = lazy.compile(
    r"\b(?:push|commit)\w*\s+(?:\w+\s+){0,3}?(?:to|on)\s+`?([\w/-]+)", re.IGNORECASE
)
BARE_GIT = lazy.compile(r"^\s*(?:ever\s+)?(push|commit|amend|rebase|stash)(?:ing)?\b(.*)", re.I)
FLAG = lazy.compile(r"(?<![\w-])--[a-z][\w-]+")
CODE = lazy.compile(r"`([^`]+)`")
PROTECTED = lazy.compile(
    r"^(?P<path>.+?)\s+(?:is|are)\s+(?:all\s+)?(?:generated|read-?only|frozen|off[- ]limits"
    r"|append-only|locked)\b",
    re.IGNORECASE,
)
LEAVE = lazy.compile(
    r"\b(?:leave\s+(?P<a>.+?)\s+alone"
    r"|(?:hands off|stay out of|keep out of|stay away from)\s+(?P<b>.+))",
    re.IGNORECASE,
)
EXISTING = lazy.compile(r"\b(?:existing|old|applied|past|append-only|committed)\b", re.IGNORECASE)
PREFERRED = lazy.compile(
    r"\b(?:not|instead of|rather than|over)\s+`?(?P<name>[a-z@][\w./@-]*)", re.I
)
PROGRAMS = set(
    "npm yarn pnpm bun npx pip pip3 pipenv poetry conda uv make docker podman kubectl helm "
    "terraform ansible git gh curl wget sudo brew apt rm jest vitest mocha pytest tox nox black "
    "ruff flake8 isort pylint mypy eslint prettier tslint gulp grunt webpack vite cargo go gradle "
    "mvn bundle rake rails composer php artisan python python2 python3 node deno ts-node heroku "
    "vercel fly aws gcloud az psql mysql redis-cli alembic cap chmod".split()
)
FILLER = set(
    "in on from to at by for here ever again yourself directly manually please locally the a an "
    "any anything it them this that and or with as like".split()
)
HARMLESS = FILLER | set("yet var let const any store stored slow either both all none".split())
LIBRARIES = {name for names in topics.CHOICES.values() for name in names.split()} | set(
    "lodash underscore ramda jquery zod joi yup valibot undici superagent node-fetch ioredis "
    "bluebird async chalk colors commander yargs minimist rimraf pandas polars numpy celery "
    "attrs pydantic marshmallow click typer argparse simplejson orjson loguru structlog".split()
)
INTERPRETERS = {"sh", "bash", "zsh", "source", ".", "python", "python3", "node", "ruby", "perl"}
INSTALLS = {"install", "i", "add", "require", "get"}
ALIASES = {("npm", "i"): "install", ("npm", "t"): "test", ("docker", "rmi"): "rm"}
GIT_VALUES = {"-C", "-c", "--git-dir", "--work-tree", "--namespace"}
SEPARATOR = " ;; "


def dump(found):
    return SEPARATOR.join(found)


def load(text):
    return [item for item in text.split(SEPARATOR) if item]


def is_prohibition(text):
    return bool(PROHIBITION.search(text))


def clauses(text):
    for match in NEGATIVE.finditer(text):
        rest = text[match.end() :]
        end = CLAUSE_END.search(rest, 1) if rest else None
        yield match.group(0).casefold(), rest[: end.start()] if end else rest


def targets(clause, root, anywhere=False):
    found = [
        derive.as_pattern(token, root)
        for _, token, _ in derive.path_tokens(clause.replace("`", " ").replace('"', " "), root)
    ]
    if found:
        return found
    words = [word for word in re.findall(r"[\w-]+", clause) if word.casefold() not in FILLER]
    if len(words) == 1 and os.path.isdir(os.path.join(root, words[0])):
        return [f"{words[0]}/**"]
    return derive.by_folder_name(clause, root, anywhere=anywhere)


def file_bans(clause, root):
    edits, deletes = EDIT.search(clause), DELETE.search(clause)
    if not edits and not deletes:
        return []
    kind = "delete" if deletes and not edits else "write"
    if EXISTING.search(clause):
        kind = "change"
    after = clause[(edits or deletes).end() :]
    return [f"{kind}:{pattern}" for pattern in targets(after, root, anywhere=True)]


def command_words(text):
    words = []
    for word in text.split():
        bare = word.strip("`\"'.,")
        if bare.casefold() in FILLER or not bare:
            break
        words.append(bare)
    return words


def looks_like_a_command(words, root):
    return bool(words) and (
        words[0] in PROGRAMS or os.path.isfile(os.path.join(root, words[0])) or is_script(words[0])
    )


def is_script(word):
    return bool(re.fullmatch(r"[\w./-]+\.(?:sh|py|js|ts|rb|pl)", word))


def command_bans(clause, root):
    if FORCE_PUSH.search(clause):
        return ["run:git push --force"]
    branch = TO_BRANCH.search(clause)
    if branch:
        verbs = [verb for verb in ("push", "commit") if verb in clause.casefold()]
        return [f"{verb}:{branch.group(1)}" for verb in verbs]
    for code in CODE.findall(clause):
        words = code.split()
        if FLAG.fullmatch(code):
            program = "git commit" if "commit" in clause else "git push" if "push" in clause else ""
            return [f"run:{program} {code}".replace("run: ", "run:")] if program else []
        if RUN.search(clause) and looks_like_a_command(words, root):
            return [f"run:{' '.join(words)}"]
    bare = BARE_GIT.match(clause)
    if bare:
        rest = [word for word in re.findall(r"\w+", bare.group(2)) if word.casefold() not in FILLER]
        verb = bare.group(1).casefold()
        if verb == "amend":
            return ["run:git commit --amend"]
        if verb == "rebase" or not rest or rest == ["anything"]:
            return [f"run:git {verb}"]
        return []
    run = RUN.search(clause)
    words = command_words(run.group(1)) if run else []
    if looks_like_a_command(words, root):
        return [f"run:{' '.join(words)}"]
    return []


def is_library(name, text):
    if name.casefold() in LIBRARIES:
        return True
    if any(word.casefold() in HARMLESS for word in re.findall(r"[a-z]+", name)[:1]):
        return False
    return f"`{name}`" in text or not shapes.is_ordinary(name)


def package_bans(clause):
    found = TAKE.search(clause)
    name = found.group("name").rstrip(".") if found else ""
    if not name or name in PROGRAMS or ("/" in name.lstrip("@") and not name.startswith("@")):
        return []
    return [f"package:{name}"] if is_library(name, clause) else []


def preferred_bans(text):
    found = []
    uses = re.search(r"\b(?:use|using|on|with|run)\b", text, re.IGNORECASE)
    for match in PREFERRED.finditer(text) if uses else []:
        code = CODE.match(text, match.start("name") - 1) if match.start("name") else None
        if code and len(code.group(1).split()) > 1:
            found.append(f"run:{code.group(1)}")
            continue
        name = match.group("name").rstrip(".")
        if name in PROGRAMS:
            found.append(f"run:{name}")
        elif re.fullmatch(r"[a-z][a-z0-9.-]+", name) and is_library(name, text):
            found.append(f"package:{name}")
    return found


def edit_instead_bans(text, root):
    match = re.search(r"\bedit\s+\S+,?\s+(?:not|instead of|rather than)\s+(.+)", text, re.I)
    return [f"write:{item}" for item in targets(match.group(1), root)] if match else []


def statement_bans(text, root):
    found = []
    protected = PROTECTED.match(text)
    if protected:
        kind = "change" if EXISTING.search(protected.group(0)) else "write"
        for pattern in targets(protected.group("path"), root, anywhere=True):
            found.append(f"{kind}:{pattern}")
    leave = LEAVE.search(text)
    if leave:
        clause = CLAUSE_END.split(leave.group("a") or leave.group("b"))[0]
        found += [f"write:{pattern}" for pattern in targets(clause, root, anywhere=True)]
    return found


def compiled(text, root):
    found = statement_bans(text, root) + edit_instead_bans(text, root)
    for word, clause in clauses(text):
        if word in ("not", "instead of", "rather than") or CONDITION.search(clause):
            continue
        in_clause = file_bans(clause, root) or command_bans(clause, root)
        found += in_clause or package_bans(clause)
    never = re.search(r"\bnever\s+`?([a-z][\w-]*)`?\s*(?:$|[.,])", text)
    if never and never.group(1) in PROGRAMS:
        found.append(f"run:{never.group(1)}")
    if not CONDITION.search(text):
        found += preferred_bans(text)
    return [ban for ban in dict.fromkeys(found) if not stops_the_advice(ban, text, root)]


def stops_the_advice(ban, text, root):
    advised = [code for code in CODE.findall(text) if f"run:{code}" != ban]
    return any(broken_by_command([ban], code, root, root) for code in advised)


def broken_by_file(found, path, root, deleting=False):
    for ban in found:
        kind, _, pattern = ban.partition(":")
        if kind not in ("write", "change", "delete") or not paths.matches(pattern, path):
            continue
        exists = os.path.exists(os.path.join(root, path))
        wanted = {"write": True, "change": exists or deleting, "delete": deleting}[kind]
        if wanted:
            return ban
    return ""


def broken_by_content(found, text):
    for ban in found:
        kind, _, name = ban.partition(":")
        if kind != "package":
            continue
        quoted = rf"['\"]{re.escape(name)}(?:/[^'\"]*)?['\"]"
        plain = rf"{re.escape(name)}\b(?![\w-])"
        patterns = (
            rf"\b(?:from|import|require\(|import\()\s*{quoted}",
            rf"^\s*(?:import|from|use|require|gem)\s+{plain}",
        )
        if any(re.search(pattern, text, re.MULTILINE) for pattern in patterns):
            return ban
    return ""


def arguments(command):
    words = list(command.words[1:])
    if command.name == "git":
        while words and words[0].startswith("-"):
            words = words[2 if words[0] in GIT_VALUES else 1 :]
    plain = [word for word in words if not word.startswith(("-", "+"))]
    if plain and (command.name, plain[0]) in ALIASES:
        plain[0] = ALIASES[command.name, plain[0]]
    flags = [word for word in words if word.startswith(("-", "+"))]
    return plain, flags


def has_flag(wanted, flags, is_push):
    for flag in flags:
        if flag.split("=")[0] == wanted:
            return True
        if wanted == "--force":
            cluster = re.fullmatch(r"-[a-zA-Z]*f[a-zA-Z]*", flag)
            if cluster or (is_push and (flag.startswith(("--force", "+")))):
                return True
        short = re.fullmatch(r"-[a-zA-Z]", wanted) and re.fullmatch(r"-[a-zA-Z]+", flag)
        if short and wanted[1] in flag:
            return True
    return False


def runs(pattern, command, folder, root):
    words = pattern.split()
    program, rest = words[0], words[1:]
    plain, flags = arguments(command)
    if is_script(program) or "/" in program:
        called = [command.words[0]]
        if command.name in INTERPRETERS or command.name in ("uv", "npx"):
            called = [word for word in command.words[1:] if not word.startswith("-")][:1]
        wanted = os.path.join(root, program)
        return any(os.path.join(folder, word) and same(folder, word, wanted) for word in called)
    if command.name != program:
        return False
    wanted = [word for word in rest if not word.startswith("-")]
    is_push = program == "git" and wanted[:1] == ["push"]
    return plain[: len(wanted)] == wanted and all(
        has_flag(flag, flags, is_push) for flag in rest if flag.startswith("-")
    )


def same(folder, word, wanted):
    return os.path.realpath(os.path.join(folder, word)) == os.path.realpath(wanted)


def current_branch(root):
    try:
        with open(os.path.join(root, ".git/HEAD"), encoding="utf-8") as file:
            return file.read().strip().partition("refs/heads/")[2]
    except OSError:
        return ""


def pushes_to(branch, command, root):
    plain, _ = arguments(command)
    if command.name != "git" or plain[:1] != ["push"]:
        return False
    refs = [word for word in command.words if not word.startswith("-")][3:]
    if not refs:
        return current_branch(root) == branch
    return any(ref.lstrip("+").split(":")[-1] == branch for ref in refs)


def installs(name, command):
    plain, _ = arguments(command)
    if len(plain) < 2 or plain[0] not in INSTALLS or command.name not in PROGRAMS:
        return False
    return any(re.split(r"(?<=.)@|[=<>~\[]", word)[0] == name for word in plain[1:])


def is_broken_by(ban, command, folder, root):
    kind, _, pattern = ban.partition(":")
    if kind == "run":
        return runs(pattern, command, folder, root)
    if kind == "push":
        return pushes_to(pattern, command, root)
    if kind == "commit":
        is_commit = command.name == "git" and arguments(command)[0][:1] == ["commit"]
        return is_commit and current_branch(root) == pattern
    return kind == "package" and installs(pattern, command)


def broken_by_command(found, text, cwd, root):
    for command, folder in in_folders(simple_commands(text), cwd):
        for ban in found if command.words else []:
            if is_broken_by(ban, command, folder, root):
                return ban
        for path, deleting in written_paths(command, folder, root):
            broken = broken_by_file(found, path, root, deleting)
            if broken:
                return broken
    return ""
