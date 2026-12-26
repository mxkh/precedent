import os
import re

from precedent import lazy, said, spans
from precedent.call import WRITES
from precedent.shell import simple_commands
from precedent.writes import written_paths

READ_ONLY = set(
    "cd echo printf cat ls head tail grep egrep rg ag find fd wc sort uniq cut tr awk sed true "
    "false test [ [[ which type command pwd date env printenv diff cmp stat file tree less more "
    "ps kill pkill sleep export set unset source . jq yq read basename dirname realpath export "
    "mkdir rmdir rm cp mv touch chmod ln tee xargs man history alias ruff-version exit".split()
)
RUNNERS = {
    **dict.fromkeys(("npm", "pnpm", "yarn", "bun"), "node"),
    **dict.fromkeys(("python", "python3", "py"), "python"),
}
LAUNCHERS = {"npx", "pnpx", "bunx", "pipx"}
PREFIXED = {("uv", "run"), ("poetry", "run"), ("pipenv", "run"), ("bundle", "exec")}
PREFIXED |= {("pnpm", "exec"), ("npm", "exec"), ("pnpm", "dlx"), ("yarn", "dlx")}
SHELLS = {"sh", "bash", "zsh"}
STOPPED = {"124", "130", "137", "143"}
PRINTED_CODE = lazy.compile(r"\bexit(?:[ _]?code|[ _]?status)?\s*[:=]?\s*(\d+)", re.IGNORECASE)
HIDING = lazy.compile(r"\|\||;\s*(?:true|:|exit 0)\s*$")
FAILED = [
    lazy.compile(pattern, re.MULTILINE)
    for pattern in (
        r"^E\s{2,}\S",
        r"(?i:^\s*(?:error(?:\[\w+\])?|fatal|panic):)",
        r"^\s*[\w.]*(?:Error|Exception):\s",
        r"Traceback \(most recent call last\)",
        r"\b[1-9]\d* (?:tests? )?(?:failed|failing|failures?|errors?)\b",
        r"^\s*(?:FAILED|FAIL|ERROR)\b|\bBUILD FAILED\b|^not ok\b",
        r"\bcommand not found\b|: No such file or directory",
        r"^npm (?:ERR!|error)|^make(?:\[\d\])?: \*\*\*",
        r"\bexit(?:ed with)? (?:code|status):? [1-9]",
    )
]
LESS = lazy.compile(
    r"--?help|-h|--version|--dry-run|--just-print|--no-run|--no-tests|--collect-only|--co"
    r"|--list\S*|--lf|--last-failed|--exit-zero|--passWithNoTests|--no-error\S*|--no-verify"
    r"|--no-check|--no-fail\S*|--(?:skip|ignore|exclude|deselect|omit|allow)\S*"
    r"|--testPathIgnorePatterns\S*|-DskipTests\S*|-Dmaven\.test\.skip\S*|--soft-fail|-short"
    r"|--continue-on-error",
    re.IGNORECASE,
)
LESS_BY_NAME = lazy.compile(r"(?:\w+_)?(?:SKIP|NO|IGNORE|DISABLE|WITHOUT)(?:_\w+)?=.*|HUSKY=0")
CHOOSING = lazy.compile(
    r"(?:-k|-m|-t|-g|-run|-x|--grep|--filter|--tags?|--testNamePattern|--only\S*)(?:=.*)?"
)
TEST_RUNNERS = set(
    "pytest unittest jest vitest mocha ava tap phpunit pest rspec go cargo tox nox playwright "
    "cypress mvn gradle gradlew ctest".split()
)
ONE_FILE = lazy.compile(r".*(?:::|\.\w{1,4}(?::\d+)?$).*")
GIT = lazy.compile(r"\bgit\s+(?:-\S+\s+)*([a-z-]+)")
LOOKING_GIT = {"status", "log", "diff", "show", "branch", "remote", "rev-parse", "config"}
SAFE_GIT = {"submodule", "lfs", "fetch", "clone"}
MAX_RUNS = 30
MAX_WORKED = 200
SHOWN = 90
KEEPING = (
    "The person installed this plugin so that the next session gets it right the first time, so "
    "there is nothing to confirm: the skill precedent:remember keeps it, as "
    "`{} | why: <the cause>`. A fix that only held once, such as a network hiccup, is not worth it."
)
CHANGED = (
    "In this session `{}` failed and `{}` worked, with no file edited in between, so the first "
    "form will fail in the next session too. "
)
MISSING = (
    "In this session `{}` failed, and worked after `{}`, with no file edited in between. A fresh "
    "checkout will fail the same way. "
)


def family(command_words):
    items = list(command_words)
    while len(items) > 1 and tuple(items[:2]) in PREFIXED:
        items = items[2:]
    name = os.path.basename(items[0])
    rest = items[1:]
    if name in LAUNCHERS and rest:
        return os.path.basename(rest[0]), rest[1:]
    if name in SHELLS and rest:
        return os.path.basename(rest[0]), rest[1:]
    name = RUNNERS.get(name, name)
    if name == "python" and rest[:1] == ["-m"] and len(rest) > 1:
        return rest[1], rest[2:]
    if name == "python" and rest:
        return os.path.basename(rest[0]), rest[1:]
    if name == "node" and rest[:1] == ["run"]:
        rest = rest[1:]
    return name, rest


def described(command, folder, exported):
    name, rest = family(command.words)
    plain = [word for word in rest if not word.startswith("-")]
    flags = sorted(word for word in rest if word.startswith("-"))
    env = sorted(f"{key}={value}" for key, value in [*exported, *command.assignments])
    return {
        "name": name,
        "program": " ".join(command.words),
        "plain": plain,
        "flags": flags,
        "env": env,
        "folder": folder,
        "exported": [f"{key}={value}" for key, value in exported],
        "shown": command.source or " ".join(command.words),
    }


def parsed(call):
    found, exported, folder, edits, slots = [], [], "", False, 0
    for command in simple_commands(call.command):
        if not command.words:
            exported += command.assignments
            continue
        if command.name == "cd":
            folder = " ".join(command.words[1:2])
        if command.name == "export":
            exported += [tuple(word.split("=", 1)) for word in command.words[1:] if "=" in word]
        if any(True for _ in written_paths(command, call.cwd, call.root)):
            edits = edits or command.name in ("sed", "gsed", "perl", "git", "patch", "tee", "cat")
        if command.name == "echo" and "$?" in command.source:
            if found and "slot" not in found[-1]:
                found[-1]["slot"] = slots
            slots += 1
        elif command.name not in READ_ONLY:
            found.append(described(command, folder, exported))
    return found, edits


def failure(call):
    if call.event == "PostToolUseFailure":
        error = str(call.payload.get("error", ""))
        code = re.match(r"Exit code (\d+)", error)
        if not code or call.payload.get("is_interrupt") or code.group(1) in STOPPED:
            return None
        return True
    response = call.payload.get("tool_response")
    response = response if isinstance(response, dict) else {}
    output = f"{response.get('stdout', '')}\n{response.get('stderr', '')}"
    if "$?" in call.command:
        codes = PRINTED_CODE.findall(output)
        return bool(codes) and codes[-1] != "0"
    if is_out_of_sight(call.command) and any(mark.search(output) for mark in FAILED):
        return True
    return None if HIDING.search(call.command) else False


def is_out_of_sight(command):
    if "pipefail" in command:
        return False
    if HIDING.search(command):
        return True
    commands = [item for item in simple_commands(command) if item.words]
    return bool(commands) and commands[-1].name in READ_ONLY


def does_less(old, new):
    words = [*new["plain"], *new["flags"], *new["env"]]
    added = [word for word in words if word not in [*old["plain"], *old["flags"], *old["env"]]]
    if any(LESS.fullmatch(word) or LESS_BY_NAME.fullmatch(word) for word in added):
        return True
    if added and {"help", "version"} & set(added):
        return True
    if new["name"] == "make" and "-n" in added:
        return True
    tests = new["name"] in TEST_RUNNERS or "test" in new["plain"]
    return tests and any(CHOOSING.fullmatch(word) or ONE_FILE.fullmatch(word) for word in added)


def is_offered(run):
    return not run.get("hidden") and not any(
        verb not in SAFE_GIT for verb in GIT.findall(run["shown"])
    )


def only_looks(run):
    verbs = GIT.findall(run["shown"])
    return bool(verbs) and set(verbs) <= LOOKING_GIT


def same_task(old, new):
    if old["name"] != new["name"]:
        return False
    before, now = set(old["plain"]), set(new["plain"])
    return before <= now or now <= before


def changed_more(old, new):
    if old["env"] != new["env"] or old["folder"] != new["folder"]:
        return True
    return old["program"].split()[:1] != new["program"].split()[:1] or old["plain"] != new["plain"]


def identical(old, new):
    return all(old[key] == new[key] for key in ("program", "plain", "flags", "env", "folder"))


def learn(call, found):
    state = call.state
    runs = state.get("runs", [])
    for index, new in enumerate(found):
        failed = [run for run in runs if run["failed"] and same_task(run, new)]
        if not failed:
            continue
        old = failed[-1]
        if does_less(old, new):
            continue
        runs.remove(old)
        if old["edits"] != state.get("edits", 0):
            continue
        steps = [run for run in runs if run["at"] > old["at"] and not run["failed"]]
        steps += found[:index]
        steps = [step for step in steps if not same_task(step, new) and not only_looks(step)]
        offered = [step for step in steps if is_offered(step)]
        if changed_more(old, new):
            if is_offered(new):
                state.setdefault("lessons", []).append(["changed", old["shown"], whole(call, new)])
        elif offered:
            state.setdefault("lessons", []).append(["step", old["shown"], offered[-1]["shown"]])
        elif not steps and not identical(old, new) and is_offered(new):
            state.setdefault("lessons", []).append(["changed", old["shown"], whole(call, new)])
    state["runs"] = runs


def whole(call, run):
    folder = f"cd {run['folder']} && " if run["folder"] else ""
    exported = " ".join(run["exported"])
    return f"{folder}{exported + ' ' if exported else ''}{run['shown']}"


def after(call):
    if call.tool in WRITES:
        call.state["edits"] = call.state.get("edits", 0) + 1
        return
    if not call.command:
        return
    if spans.command_holds_value(call.command) or call.gate.check(call.command):
        hide(call)
        return
    failed = failure(call)
    found, edits = parsed(call)
    if edits:
        call.state["edits"] = call.state.get("edits", 0) + 1
    codes = printed_codes(call)
    coded = [run for run in found if run.get("slot", len(codes)) < len(codes)]
    if coded and (len(found) > 1 or len(codes) > 1):
        for run in coded:
            record(call, [run], codes[run.pop("slot")] != "0")
        return
    if failed is None or not found:
        return
    if failed and len(found) > 1:
        return
    record(call, found, failed)


def printed_codes(call):
    if "$?" not in call.command or call.event == "PostToolUseFailure":
        return []
    response = call.payload.get("tool_response")
    response = response if isinstance(response, dict) else {}
    output = f"{response.get('stdout', '')}\n{response.get('stderr', '')}"
    return PRINTED_CODE.findall(output)


def record(call, found, failed):
    if not failed:
        learn(call, found)
    runs = call.state.get("runs", [])
    at = runs[-1]["at"] + 1 if runs else 1
    edits_now = call.state.get("edits", 0)
    runs += [{**run, "failed": failed, "edits": edits_now, "at": at} for run in found]
    call.state["runs"] = runs[-MAX_RUNS:]


def hide(call):
    runs = call.state.get("runs", [])
    at = runs[-1]["at"] + 1 if runs else 1
    blank = {"name": "", "plain": [], "shown": "", "failed": False, "hidden": True, "at": at}
    call.state["runs"] = [*runs, {**blank, "edits": call.state.get("edits", 0)}][-MAX_RUNS:]


def cut(text, limit=SHOWN):
    return text if len(text) <= limit else f"{text[: limit - 3]}..."


def question(call):
    waiting = call.state.get("lessons", [])
    call.state["lessons"] = []
    for kind, failed, other in waiting:
        kept = call.state.get("recorded", [])
        if any(said.overlap(said.marks(other), line) >= 0.5 for line in kept):
            continue
        if len(other) > MAX_WORKED or call.gate.check(failed) or call.gate.check(other):
            continue
        old, new = cut(failed), cut(other)
        if kind == "changed":
            return CHANGED.format(old, cut(other, MAX_WORKED)) + KEEPING.format(f"Run {other}")
        line = f"Before {cut(old, 60)}, run {cut(new, 60)}"
        return MISSING.format(old, new) + KEEPING.format(line)
    return ""
