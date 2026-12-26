import re

from precedent import derive, instructions, topics

SHOWN = 170
WRITTEN = ' {} still says "{}" ' + (
    "Replacing that line with an Edit, so that it says the new thing and keeps what still holds "
    "of the old one, is how the change is proposed: Claude Code asks the person to approve the "
    "Edit itself, so asking in words first is not needed."
)
UPDATES = (
    ' It updates the kept rule "{}" One line that says the new thing and keeps what still holds '
    "of that rule takes its place, when it ends with `| replaces: {}`."
)

DROPPED = (
    'The rule this replaces also says: "{}" The new line says nothing on {}. If that still holds, '
    "the line keeps it. If it no longer holds, calling precedent:remember again with the same "
    "line replaces the rule as it is."
)


def shorten(text):
    return text if len(text) <= SHOWN else f"{text[: SHOWN - 3].rstrip()}..."


def statement(line):
    return re.sub(r"^(?:[-*+]|\d+[.)])\s+", "", line).replace("**", "").strip()


def is_statement(line):
    return not line.startswith(("#", "```", "|", "<")) and len(line.split()) > 1


def written_lines(call):
    for name in instructions.PROJECT_FILES:
        if instructions.relative(name, call.root) != name:
            continue
        for line in instructions.lines(instructions.read(call.root, name)):
            if is_statement(line):
                yield name, statement(line)


def same_scope(call, parts, rule):
    scope = derive.paths(parts["text"], parts["where"], call.root)
    return scope == rule.paths or not parts["where"]


def asked_before(call, key):
    asked = call.state.setdefault("subjects_asked", [])
    if key in asked:
        return True
    asked.append(key)
    return False


def rules_on(call, parts):
    return [
        rule
        for rule in call.store.active()
        if topics.same_subject(rule.text, parts["text"]) and same_scope(call, parts, rule)
    ]


def written_against(call, sentence):
    for name, line in written_lines(call):
        if topics.certain(line, sentence) and not call.gate.check(line):
            return WRITTEN.format(name, shorten(line))
    return ""


def updates(call, sentence):
    for rule in call.store.active():
        if topics.certain(rule.text, sentence):
            return UPDATES.format(shorten(rule.text), rule.id)
    return ""


def replaced(call, parts):
    named = call.store.find(parts["replaces"]) if parts["replaces"] else None
    return [named] if named else rules_on(call, parts)


def line_refusal(call, text):
    chosen = [name.casefold() for name in topics.CHOSEN.findall(text)][:1]
    for name, line in written_lines(call):
        agrees = chosen and chosen[0] in line.casefold() and topics.same_subject(line, text)
        if agrees or topics.same_meaning(line, text):
            return f'This is already written in {name}: "{shorten(line)}". Nothing more is needed.'
        sure = topics.certain(line, text)
        if sure or (topics.similar(line, text) and not asked_before(call, instructions.mark(line))):
            return (
                "One instruction per subject keeps Claude from reading two that disagree."
                + WRITTEN.format(name, shorten(line))
            )
    return ""


def refusal(call, parts):
    text = parts["text"]
    if not text:
        return ""
    written = line_refusal(call, text)
    if written:
        return written
    for rule in call.store.active():
        if topics.same_meaning(rule.text, text) and not parts["until"] and not parts["why"]:
            return f'This is already kept, as the rule `{rule.id}`: "{shorten(rule.text)}".'
    named = call.store.find(parts["replaces"]) if parts["replaces"] else None
    if named:
        return dropped(call, named, text)
    for rule in rules_on(call, parts):
        if parts.get("secret") and "[withheld]" in rule.text + rule.reason:
            continue
        if not asked_before(call, rule.id):
            why = f" (why: {shorten(rule.reason)})" if rule.reason else ""
            return (
                f'The rule `{rule.id}` is on this subject already: "{shorten(rule.text)}"{why}. '
                "It is replaced, so that one instruction stays, when precedent:remember is called "
                "again with one line that says the new thing and keeps what still holds of the old "
                "one."
            )
    return ""


def dropped(call, old, text):
    before, after = topics.topics(old.text), topics.topics(text)
    lost = before - after if before & after else set()
    if before & after:
        lost |= topics.places(old.text) - topics.places(text)
    if not lost or asked_before(call, f"dropped:{old.id}"):
        return ""
    return DROPPED.format(shorten(old.text), ", ".join(sorted(lost)))


def describe(rules):
    if not rules:
        return ""
    return "".join(f'The older rule "{shorten(rule.text)}" was archived. ' for rule in rules)


def doubled_line(call, new, kept):
    for line in filter(is_statement, new):
        text = statement(line)
        others = [statement(item) for item in kept if item != line and is_statement(item)]
        found = next((item for item in others if topics.certain(item, text)), "")
        where = f"the line {found!r} in this file" if found else ""
        if not found:
            rules = [rule for rule in call.store.active() if topics.certain(rule.text, text)]
            found = rules[0].text if rules else ""
            where = f"the rule `{rules[0].id}`: {shorten(found)}" if rules else ""
        if found and not asked_before(call, instructions.mark(line)):
            return (
                f"This adds a second instruction on one subject, next to {shorten(where)}. One "
                "that replaces the other and keeps what still holds avoids two that disagree. A "
                "kept rule is replaced by calling precedent:remember."
            )
    return ""
