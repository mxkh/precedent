import os
import re

from precedent import said, spans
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
PRINTED_CODE = re.compile(r"\bexit(?:[ _]?code|[ _]?status)?\s*[:=]?\s*(\d+)", re.IGNORECASE)
MAX_RUNS = 30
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
    shown = [f"{key}={value}" for key, value in command.assignments] + command.words
    return {
        "name": name,
        "program": " ".join(command.words),
        "plain": plain,
        "flags": flags,
        "env": env,
        "folder": folder,
        "shown": " ".join(shown),
    }


def parsed(call):
    found, exported, folder, edits = [], [], "", False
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
        if command.name not in READ_ONLY:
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
    output = str(response.get("stdout", "")) if isinstance(response, dict) else ""
    if "$?" in call.command:
        codes = PRINTED_CODE.findall(output)
        return bool(codes) and codes[-1] != "0"
    return False


def same_task(old, new):
    if old["name"] != new["name"]:
        return False
    before, now = set(old["plain"]), set(new["plain"])
    return before <= now or now <= before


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
        runs.remove(old)
        if old["edits"] != state.get("edits", 0):
            continue
        if not identical(old, new):
            state.setdefault("lessons", []).append(["changed", old["shown"], whole(call, new)])
            continue
        steps = [run for run in runs if run["at"] > old["at"] and not run["failed"]]
        steps += found[:index]
        steps = [step for step in steps if not same_task(step, new)]
        if steps:
            state.setdefault("lessons", []).append(["step", old["shown"], steps[-1]["shown"]])
    state["runs"] = runs


def whole(call, run):
    folder = f"cd {run['folder']} && " if run["folder"] else ""
    outer = [item for item in run["env"] if not run["shown"].startswith(item)]
    exported = " ".join(item for item in outer if item not in run["shown"])
    return f"{folder}{exported + ' ' if exported else ''}{run['shown']}"


def after(call):
    if call.tool in WRITES:
        call.state["edits"] = call.state.get("edits", 0) + 1
        return
    if not call.command or spans.command_holds_value(call.command):
        return
    if call.gate.check(call.command):
        return
    failed = failure(call)
    found, edits = parsed(call)
    if edits:
        call.state["edits"] = call.state.get("edits", 0) + 1
    if failed is None or not found:
        return
    if not failed:
        learn(call, found)
    if failed and len(found) > 1:
        return
    runs = call.state.get("runs", [])
    at = runs[-1]["at"] + 1 if runs else 1
    edits_now = call.state.get("edits", 0)
    runs += [{**run, "failed": failed, "edits": edits_now, "at": at} for run in found]
    call.state["runs"] = runs[-MAX_RUNS:]


def cut(text, limit=SHOWN):
    return text if len(text) <= limit else f"{text[: limit - 3]}..."


def question(call):
    waiting = call.state.get("lessons", [])
    call.state["lessons"] = []
    for kind, failed, other in waiting:
        kept = call.state.get("recorded", [])
        if any(said.overlap(said.marks(other), line) >= 0.5 for line in kept):
            continue
        if call.gate.check(failed) or call.gate.check(other):
            continue
        old, new = cut(failed), cut(other)
        if kind == "changed":
            return CHANGED.format(old, new) + KEEPING.format(f"Run {cut(new, 90)}")
        line = f"Before {cut(old, 60)}, run {cut(new, 60)}"
        return MISSING.format(old, new) + KEEPING.format(line)
    return ""
