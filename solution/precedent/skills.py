import re

from precedent import capture, ending, remember, withhold

NAME = re.compile(r"(?:precedent:)?(remember|end)")
TYPED = re.compile(r"\s*/precedent:(remember|end)\s+(.+)", re.DOTALL)

REFUSALS = {"remember": remember.refusal, "end": ending.refusal}
ACTIONS = {"remember": remember.keep, "end": ending.finish}


def called(call):
    match = NAME.fullmatch(str(call.input.get("skill", "")))
    args = str(call.input.get("args") or "").strip()
    return (match.group(1), args) if match and args and match.group(1) in ACTIONS else ("", "")


def before(call):
    name, args = called(call)
    reason = REFUSALS[name](call, args) if name else ""
    if name and not call.gate.check(withhold.redact(args)):
        capture.record(call, withhold.redact(args))
    return call.deny(reason) if reason else None


def after(call):
    name, args = called(call)
    return ACTIONS[name](call, args) if name else ""


def typed(call, prompt):
    match = TYPED.match(prompt)
    if not match or match.group(1) not in ACTIONS:
        return ""
    name, args = match.group(1), match.group(2).strip()
    return REFUSALS[name](call, args) or ACTIONS[name](call, args)
