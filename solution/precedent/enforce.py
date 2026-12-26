import re

from precedent import bans, instructions, lazy, lifting
from precedent.call import WRITES
from precedent.store import Rule, today

EXPLICIT = lazy.compile(r"\b(?:never|don'?t|do not|must not)\b", re.IGNORECASE)
LITERAL = lazy.compile(r"`[^`]+`|[\w.*-]+/|\w\.\w|\bforce[- ]push", re.IGNORECASE)
SHOWN = 230
ASK = (
    "It stands until the person lifts it by naming it. If there is no other way, one question to "
    "them that names this rule, such as whether to lift it this once, settles it."
)


def shorten(text):
    return text if len(text) <= SHOWN else f"{text[: SHOWN - 3].rstrip()}..."


def written_rules(call):
    for name in instructions.PROJECT_FILES:
        for line in instructions.lines(instructions.read(call.root, name)):
            text = re.sub(r"^(?:[-*+]|\d+[.)])\s+", "", line).replace("**", "")
            if EXPLICIT.search(text) and LITERAL.search(text):
                ban = bans.dump(bans.compiled(text, call.root))
                yield Rule(text=text, ban=ban, id=f"{name}#{instructions.mark(line)}")


def banned(call):
    rules = [*call.store.active(), *written_rules(call)]
    return [(rule, bans.load(rule.ban)) for rule in rules if rule.ban]


def new_text(call):
    return str(call.input.get("new_string") or call.input.get("content") or "")


def broken(call, found):
    if call.tool in WRITES:
        target = call.target
        by_file = bans.broken_by_file(found, target, call.root) if target else ""
        return by_file or bans.broken_by_content(found, new_text(call))
    if call.command:
        return bans.broken_by_command(found, call.command, call.cwd, call.root)
    return ""


def note_overrides(call, prompt):
    call.state["lifted"] = lifting.lifted(call, prompt, banned(call))


def standing(call):
    lifted = call.state.get("lifted", [])
    for rule, found in banned(call):
        kept = [ban for ban in found if [rule.id, ban] not in lifted]
        if kept:
            yield rule, kept


def after(call):
    lifted = call.state.get("lifted", [])
    if call.command and lifted and call.event == "PostToolUse":
        used = [
            bans.broken_by_command([ban], call.command, call.cwd, call.root) for _, ban in lifted
        ]
        call.state["lifted"] = [item for item, done in zip(lifted, used) if not done]


def count(call, rule):
    kept = call.store.state()
    breaks = kept.setdefault("breaks", {})
    breaks[rule.id] = breaks.get(rule.id, 0) + 1
    kept.setdefault("last_break", {})[rule.id] = today()
    call.store.save_state(kept)
    here = call.state.setdefault("breaks", {})
    here[rule.id] = here.get(rule.id, 0) + 1
    return here[rule.id]


def explain(call, rule, ban, times):
    why = f" Why: {shorten(rule.reason)}." if rule.reason else ""
    who = f" Agreed by {rule.who} on {rule.when}." if rule.who else " It is in the instructions."
    told = f'"{shorten(rule.text)}"{why}{who}'
    if call.command and not ban.startswith(("write", "change", "delete")) and times == 1:
        return f"Reminder of a rule in this project: {told} The command was not run. {ASK}"
    done = "run" if call.command else "written"
    return f"This breaks a rule in this project: {told} Nothing was {done}. {ASK}"


def before(call):
    for rule, found in standing(call):
        ban = broken(call, found)
        if ban:
            return call.deny(explain(call, rule, ban, count(call, rule)))
    return None
