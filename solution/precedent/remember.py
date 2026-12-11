import re
import subprocess

from precedent.store import Refused, Rule, flat

PARTS = ("why", "where", "until", "replaces")
SPLIT = re.compile(rf"\s*\|\s*({'|'.join(PARTS)})\s*:\s*", re.IGNORECASE)
EMPTY = {"not given", "none", "n/a", "unknown", "not stated", "-"}
MAX_LINE = 600
TOO_LONG = "This line is too long to keep: one sentence, with the reason after `| why:`, is enough."


def parse_line(line):
    pieces = SPLIT.split(flat(line or ""))
    found = dict.fromkeys(PARTS, "")
    found["text"] = pieces[0].strip().strip("\"'").strip()
    for key, value in zip(pieces[1::2], pieces[2::2]):
        given = value.strip().strip("\"'").strip()
        found[key.lower()] = "" if given.casefold() in EMPTY else given
    return found


def person(root):
    try:
        found = subprocess.run(
            ["git", "config", "user.name"],
            cwd=root,
            capture_output=True,
            text=True,
            timeout=3,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return ""
    return flat(found.stdout)


def refusal(call, line):
    if len(line) > MAX_LINE:
        return TOO_LONG
    if call.gate.check(line) or any(call.gate.check(part) for part in parse_line(line).values()):
        return call.secret_refusal()
    return ""


def build(call, line):
    parts = parse_line(line)
    return Rule(text=parts["text"], reason=parts["why"], who=person(call.root))


def describe(rule):
    return f"Kept for later sessions: {rule.text}"


def keep(call, line):
    if not parse_line(line)["text"]:
        return ""
    try:
        rule = call.store.add(build(call, line))
    except Refused as refused:
        if str(refused) == "linked-folder":
            return "Not kept: the .claude folder is a link that leads out of the project."
        return f"Not kept. {call.secret_refusal()}"
    return describe(rule)
