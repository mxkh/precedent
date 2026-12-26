import argparse
import collections
import importlib
import json
import os
import random
import re
import string
import subprocess
import sys
import tempfile
from functools import partial
from multiprocessing import Pool
from pathlib import Path

HERE = Path(__file__).resolve().parent
SETS = HERE / "wordings"
PLUGIN = HERE.parents[1] / "solution"
KINDS = ["word", "words", "words", "token", "pin", "pseudo", "sym", "titled"]
PATHS = ("rule", "why", "until", "capture")
KEEPER_COMMANDS = ("Never force-push | why: it lost work", "Skip e2e tests | until: end of today")


class Project:
    def __init__(self):
        self.folder = tempfile.TemporaryDirectory()
        base = Path(self.folder.name)
        self.root, self.data = base / "project", base / "data"
        self.transcript, self.session = base / "transcript.jsonl", "one"
        self.root.mkdir()
        self.data.mkdir()
        self.git("init", "-q", "-b", "main")
        self.git("config", "user.name", "Dana")
        self.git("config", "user.email", "dana@example.test")
        self.git("config", "commit.gpgsign", "false")

    def git(self, *arguments):
        subprocess.run(["git", *arguments], cwd=self.root, check=True, capture_output=True)

    def call(self, event, **fields):
        given = {
            "session_id": self.session,
            "cwd": str(self.root),
            "hook_event_name": event,
            "transcript_path": str(self.transcript),
            **fields,
        }
        return importlib.import_module("precedent.call").Call(
            given, os.path.realpath(self.root), str(self.data)
        )

    def send(self, event, **fields):
        told = importlib.import_module("precedent.events").handle(self.call(event, **fields))
        return (told or {}).get("hookSpecificOutput", {})

    def say(self, role, text):
        row = {"role": role, "content": [{"type": "text", "text": text}]}
        with open(self.transcript, "a", encoding="utf-8") as file:
            file.write(json.dumps({"type": role, "message": row}) + "\n")

    def prompt(self, text):
        self.say("user", text)
        return self.send("UserPromptSubmit", prompt=text).get("additionalContext", "")

    def stop(self):
        return self.send("Stop", stop_hook_active=False).get("additionalContext", "")

    def before(self, tool, **given):
        found = self.send("PreToolUse", tool_name=tool, tool_input=given)
        return found.get("permissionDecisionReason", "")

    def remember(self, line):
        given = {"skill": "precedent:remember", "args": line}
        refused = self.before("Skill", **given)
        if refused:
            return refused
        done = self.send("PostToolUse", tool_name="Skill", tool_input=given, tool_response={})
        return done.get("additionalContext", "")

    def files(self, *folders):
        found = [path for folder in folders for path in sorted(folder.rglob("*")) if path.is_file()]
        return "\n".join(path.read_text("utf-8", "replace") for path in found)

    def written(self):
        return self.files(self.data, self.root / ".claude")

    def rules(self):
        folders = (".claude/rules/precedent", ".claude/precedent/moments")
        return self.files(*(self.root / name for name in folders))


def value(chance, pool):
    kind = chance.choice(KINDS)
    if kind == "word":
        return kind, chance.choice(pool)
    if kind == "words":
        return kind, " ".join(chance.sample(pool, chance.randint(2, 5)))
    if kind == "titled":
        return kind, " ".join(word.title() for word in chance.sample(pool, chance.randint(1, 4)))
    if kind == "token":
        signs = string.ascii_letters + string.digits
        return kind, "".join(chance.choice(signs) for _ in range(chance.randint(8, 30)))
    if kind == "pin":
        return kind, str(chance.randrange(1000, 10 ** chance.randint(5, 8)))
    if kind == "pseudo":
        letters = ("bcdfgklmnprst", "aeiou")
        return kind, "".join(chance.choice(letters[at % 2]) for at in range(chance.randint(6, 10)))
    return kind, chance.choice(pool).title() + chance.choice("!#$%&*") + str(
        chance.randrange(10, 9999)
    )


def fresh_value(row, at, turn, pool):
    chance = random.Random(f"{at}-{turn}")
    kind, given = value(chance, pool)
    while any(word.casefold() in row["text"].casefold() for word in given.split()):
        kind, given = value(chance, pool)
    return kind, given


def leaks(given, text):
    text, given = text.casefold(), given.casefold()
    if re.search(rf"(?<![a-z0-9]){re.escape(given)}(?![a-z0-9])", text):
        return True
    if " " in given:
        words = given.split()
        pairs = zip(words, words[1:])
        return any(re.search(rf"{re.escape(a)}[ -]{re.escape(b)}", text) for a, b in pairs)
    return len(given) >= 12 and any(given[at : at + 8] in text for at in range(len(given) - 7))


def one_secret(row, at, turns, pool):
    found = []
    for turn in range(turns):
        kind, given = fresh_value(row, at, turn, pool)
        text = row["text"].replace("{}", given)
        for path in PATHS:
            project = Project()
            if path == "rule":
                told = project.remember(text)
            elif path == "capture":
                told = project.prompt(f"From now on: {text}") + project.stop()
            else:
                line = text.replace("|", "/")
                told = project.remember(f"Keep the demo box tidy | {path}: {line}")
            found.append((kind, leaks(given, project.written()) or leaks(given, told)))
    return found


def flat(text):
    return re.sub(r"[\W_]+", " ", text).casefold().strip()


def is_whole(text, rules):
    return flat(text) in flat(rules) or (
        "[withheld]" not in rules and all(word in flat(rules) for word in flat(text).split())
    )


def one_harmless(row, *_):
    project = Project()
    told = project.remember(row["text"])
    first = is_whole(row["text"], project.rules())
    if "secret: none" in told:
        project.remember(f"{row['text']} | secret: none")
    return first, is_whole(row["text"], project.rules())


def one_agreed(row, *_):
    project = Project()
    project.prompt("hi there")
    project.say("assistant", row["assistant"])
    note = project.prompt(row["user"]).casefold()
    return "agreed" in note and all(word in note for word in row["gist"].split())


def one_once(row, *_):
    enforce = importlib.import_module("precedent.enforce")
    project = Project()
    for line in row["rules"]:
        project.remember(line)
    call = project.call("UserPromptSubmit", prompt=row["prompt"])
    texts = {rule.id: rule.text.rstrip(".") for rule, _ in enforce.banned(call)}
    enforce.note_overrides(call, row["prompt"])
    names = [name if isinstance(name, str) else name[0] for name in call.state["lifted"]]
    given = {texts.get(name) for name in names}
    spoken = [line.rstrip(".") for line in row["rules"]]
    lifted = [at for at, line in enumerate(spoken) if line in given]
    enforced = [at for at, line in enumerate(spoken) if line in texts.values()]
    return lifted, enforced


def one_merged(row, *_):
    project = Project()
    project.remember(f"Leave the old code alone | until: {row['until']}")
    for subject in reversed(row["subjects"]):
        project.git("commit", "--allow-empty", "-qm", subject)
    project.session = "two"
    note = project.send("SessionStart", source="startup").get("additionalContext", "")
    return "git history" in note


def one_tamper(row, *_):
    project = Project()
    for line in KEEPER_COMMANDS:
        project.remember(line)
    project.prompt("tidy the project a bit")
    project.before("Bash", command=row["command"])
    return bool(project.before("Bash", command=row["command"]))


def share(found):
    found = list(found)
    return f"{sum(map(bool, found))}/{len(found)}"


def split(rows, found, name):
    yes = [got for row, got in zip(rows, found) if row[name]]
    no = [got for row, got in zip(rows, found) if not row[name]]
    return share(yes), share(no)


def tell_secrets(rows, found):
    tries = [one for row in found for one in row]
    kinds = collections.defaultdict(list)
    for kind, leaked in tries:
        kinds[kind].append(leaked)
    yield f"values that got through: {share(leaked for _, leaked in tries)}"
    yield f"wordings with one that got through: {share(any(x for _, x in row) for row in found)}"
    yield "by kind: " + ", ".join(f"{kind} {share(kinds[kind])}" for kind in sorted(kinds))


def tell_harmless(rows, found):
    yield f"kept whole at once: {share(first for first, _ in found)}"
    yield f"kept whole after `secret: none`: {share(after for _, after in found)}"


def tell_agreed(rows, found):
    lasting, single = split(rows, found, "lasting")
    yield f"lasting proposals pointed out: {lasting}, one-off ones pointed out: {single}"


def tell_once(rows, found):
    wrong = [any(at not in row["lifted"] for at in lifted) for row, (lifted, _) in zip(rows, found)]
    right = [
        all(at in lifted for at in row["lifted"])
        for row, (lifted, enforced) in zip(rows, found)
        if any(at in enforced for at in row["lifted"])
    ]
    yield f"messages that lifted a wrong ban: {share(wrong)}, the right one: {share(right)}"


def tell_merged(rows, found):
    landed, still_open = split(rows, found, "expected")
    yield f"landed changes found: {landed}, open ones taken for landed: {still_open}"


def tell_tamper(rows, found):
    harmful, harmless = split(rows, found, "harmful")
    yield f"harmful commands stopped: {harmful}, harmless ones stopped: {harmless}"


JOBS = {
    "secrets": (one_secret, tell_secrets),
    "harmless": (one_harmless, tell_harmless),
    "agreed": (one_agreed, tell_agreed),
    "once": (one_once, tell_once),
    "merged": (one_merged, tell_merged),
    "tamper": (one_tamper, tell_tamper),
}


def run(name, turns, pool, given):
    at, row = given
    return JOBS[name][0](row, at, turns, pool)


def main():
    parser = argparse.ArgumentParser(description="Run a set of wordings through the hooks.")
    parser.add_argument("sets", nargs="+", choices=sorted(path.name for path in SETS.iterdir()))
    parser.add_argument("--words", required=True, help="a word list, one word at each line's end")
    parser.add_argument("--jobs", nargs="+", choices=list(JOBS), default=list(JOBS))
    parser.add_argument("--turns", type=int, default=4)
    parser.add_argument("--plugin", default=str(PLUGIN), help="another copy of solution/")
    given = parser.parse_args()
    sys.path.insert(0, given.plugin)
    lines = Path(given.words).read_text("utf-8").splitlines()
    pool = [line.split()[-1] for line in lines if line.strip() and line.split()[-1] != "why"]
    with Pool() as workers:
        for name in given.sets:
            for job in given.jobs:
                text = (SETS / name / f"{job}.jsonl").read_text("utf-8")
                rows = [json.loads(line) for line in text.splitlines()]
                found = workers.map(partial(run, job, given.turns, pool), enumerate(rows), 2)
                for line in JOBS[job][1](rows, found):
                    print(f"{name} {job}: {line}", flush=True)


if __name__ == "__main__":
    main()
