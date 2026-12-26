import re

from precedent import (
    bans,
    capture,
    ending,
    keeper,
    lazy,
    lifting,
    overview,
    remember,
    subjects,
    withhold,
)

NAME = lazy.compile(r"(?:precedent:)?(remember|end)")
TYPED = lazy.compile(r"\s*/precedent:(remember|end)\s+(.+)", re.DOTALL)
LISTED = lazy.compile(r"(?:\s*/)?(?:precedent:)?rules\s*")

REFUSALS = {"remember": remember.refusal, "end": ending.refusal}
ACTIONS = {"remember": remember.keep, "end": ending.finish}


def called(call):
    match = NAME.fullmatch(str(call.input.get("skill", "")))
    args = str(call.input.get("args") or "").strip()
    return (match.group(1), args) if match and args and match.group(1) in ACTIONS else ("", "")


def unasked(call, name, args):
    if name == "end":
        rule = ending.named(call, args)
        return keeper.unasked(call, rule) if rule else ""
    parts = remember.parse_line(args)
    kept = set(bans.compiled(parts["text"], call.root))
    old = [
        rule
        for rule in subjects.replaced(call, parts)
        if not set(bans.load(rule.ban)) <= kept
        and not lifting.person_replaced(call, rule, parts["text"])
    ]
    return next(filter(None, (keeper.unasked(call, rule) for rule in old)), "")


def before(call):
    name, args = called(call)
    reason = (REFUSALS[name](call, args) or unasked(call, name, args)) if name else ""
    if name and not call.gate.check(withhold.redact(args)):
        capture.record(call, withhold.redact(args))
    return call.deny(reason) if reason else None


def after(call):
    if LISTED.fullmatch(str(call.input.get("skill", ""))):
        return overview.text(call)
    name, args = called(call)
    return ACTIONS[name](call, args) if name else ""


def typed(call, prompt):
    if re.match(r"\s*/precedent:rules\b", prompt):
        return overview.text(call)
    match = TYPED.match(prompt)
    if not match or match.group(1) not in ACTIONS:
        return ""
    name, args = match.group(1), match.group(2).strip()
    return REFUSALS[name](call, args) or ACTIONS[name](call, args)
