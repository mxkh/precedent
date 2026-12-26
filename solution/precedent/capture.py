import datetime
import re

from precedent import agreed, derive, detect, lazy, said, subjects, words

NOTE = (
    "Project memory: a convention, decision or limit the person states for this project, even in "
    "passing, reaches later sessions only if the skill precedent:remember is called with it, for "
    "example `Use ruff for formatting | why: black was slow`. One-off requests, questions and "
    "opinions are not recorded, and secret values never are."
)
POINTED_OUT = (
    'The person\'s message states: "{}" Nothing has recorded it. If it is meant to last, calling '
    "the skill precedent:remember with it keeps it for later sessions."
)
AGREED = (
    'The person agreed to what you proposed: "{}" Nothing has recorded it. If it is meant to last, '
    "calling the skill precedent:remember with it keeps it for later sessions."
)
SECRET = (
    "The person's message seems to hold a secret value. The plugin keeps no secret value, and it "
    "does not belong in CLAUDE.md or a note either."
)
POINTER = (
    "If the statement is meant to last, the skill precedent:remember records a pointer in its "
    "place, with nothing for the person to confirm: `Credentials for X: read from {}`."
)
UNTIL = (
    " It has an end, and a rule with an end is kept so that other sessions follow it until then: "
    "`... | until: {}`."
)
QUESTION = (
    "The person {}: {} It is not recorded yet. A lasting convention, even one that files do "
    "not follow yet, is kept by the skill precedent:remember: `{}`. If it is a one-off or an "
    "opinion, saying so is enough."
)
SECRET_QUESTION = (
    "The person said something lasting that may hold a secret value, so it was not recorded.{} "
    "Without a pointer, the next session will not know where to look. "
    "The skill precedent:remember with `Credentials for X: read from {}` records that. It holds "
    "no value, so there is nothing to confirm or offer."
)
REFERS = lazy.compile(
    r"\b(?:it|that|this|these|those|them|both|one|ones|pieces?|parts?|half|halves|bits?"
    r"|the (?:code|key|value|thing|same|rest))\b",
    re.IGNORECASE,
)
SHOWN = 130
ASKED = 2


def shorten(text):
    return text if len(text) <= SHOWN else f"{text[: SHOWN - 3].rstrip()}..."


def with_end(sentence):
    until, _ = derive.end(sentence, "", datetime.date.today())
    return UNTIL.format(shorten(until)) if until else ""


def with_context(call, sentence):
    return (
        subjects.written_against(call, sentence)
        or extends(call, sentence)
        or subjects.updates(call, sentence)
        or with_end(sentence)
    )


def env_name(call, prompt):
    held = call.gate.names_held_in(prompt)[:1]
    if held:
        return held[0], f" The project's .env file has this value under the name {held[0]}."
    return " or ".join(call.gate.names()[:4]) or "ENV_NAME", ""


def kept(sentence):
    return {"mark": said.mark(sentence), "words": said.marks(sentence)}


SAME = set(
    "keep keeps kept using use used uses still always remember please again continue stay stick "
    "from now on make sure we our let us just also".split()
)
NUMBER = lazy.compile(r"\d+(?:[.,]\d+)?")


def akin(one, two):
    size = min(len(one), len(two)) - 1
    return one == two or (size >= 4 and one[:size] == two[:size])


def new_detail(text, sentence):
    known = words.stems(text) | words.stems(" ".join(SAME))
    added = [stem for stem in words.stems(sentence) if not any(akin(stem, old) for old in known)]
    numbers = set(NUMBER.findall(sentence)) - set(NUMBER.findall(text))
    return bool(added or numbers)


def kept_rule(call, sentence):
    marks = said.marks(sentence)
    found = [
        (said.overlap(said.marks(rule.text), marks), rule)
        for rule in call.store.active()
        if max(
            said.overlap(said.marks(rule.text), marks), said.overlap(marks, said.marks(rule.text))
        )
        >= 0.5
    ]
    return max(found, key=lambda item: item[0], default=(0, None))[1]


def already_written(call, sentence):
    marks = said.marks(sentence)
    return any(
        said.overlap(said.marks(line), marks) >= 0.8 and not new_detail(line, sentence)
        for _, line in subjects.written_lines(call)
    )


def already_kept(call, sentence):
    rule = kept_rule(call, sentence)
    return already_written(call, sentence) or (bool(rule) and not new_detail(rule.text, sentence))


def extends(call, sentence):
    rule = kept_rule(call, sentence)
    if rule and new_detail(rule.text, sentence):
        return subjects.UPDATES.format(subjects.shorten(rule.text), rule.id)
    return ""


def note(call, prompt):
    first = not call.state.get("started")
    found = detect.statements(prompt)
    mine = said.sentences(prompt)
    pasted = said.without_notices(prompt)
    held = any(map(call.gate.check, [*mine, "\n".join(mine)])) or bool(call.gate.sure(pasted))
    call.state["held"] = held or call.state.get("held", False)
    safe = [
        (sentence, strong)
        for sentence, strong in found
        if not call.gate.check(sentence) and not already_kept(call, sentence)
    ]
    if call.state["held"]:
        safe = [item for item in safe if not REFERS.search(item[0])]
    strong_count = sum(strong for _, strong in found)
    waiting = [sentence for sentence, strong in safe if strong]
    secret = held and strong_count > len(waiting)
    call.state.update(
        started=True,
        recorded=[],
        open=[kept(part) for part in waiting],
        agreed={},
        secret=secret,
        asked=False,
    )
    if held:
        name, where = env_name(call, prompt)
        call.state["env_name"] = [name, where]
        return f"{SECRET}{where} {POINTER.format(name)}"
    offer, sure = agreed.agreed(call, prompt)
    if offer and not already_kept(call, offer):
        call.state["agreed"] = kept(offer) if sure else {}
        return AGREED.format(offer) + with_context(call, offer)
    if safe:
        sentence = call.gate.fence(waiting[0] if waiting else safe[0][0])
        return POINTED_OUT.format(shorten(sentence)) + with_context(call, sentence)
    return NOTE if first else ""


def record(call, line):
    call.state["recorded"] = [*call.state.get("recorded", []), said.marks(line)]
    call.state["secret"] = False


def is_covered(call, marks):
    return any(
        max(said.overlap(line, marks), said.overlap(marks, line)) >= 0.5
        for line in call.state.get("recorded", [])
    )


def question(call):
    said_now = call.state.get("open", [])
    waiting = [item for item in said_now if not is_covered(call, item["words"])]
    if len(call.state.get("recorded", [])) >= len(said_now):
        waiting = []
    if call.state.get("asked"):
        return ""
    if waiting:
        call.state["asked"] = True
        marks = {item["mark"] for item in waiting}
        heard = [part for part in said.spoken(call) if said.mark(part) in marks][-len(waiting) :]
        heard = [call.gate.fence(part) for part in heard]
        if not heard:
            return QUESTION.format("said", "something lasting.", "<the rule>")
        shown = " ".join(f'"{shorten(sentence)}"' for sentence in heard[:ASKED])
        return QUESTION.format("said", shown, shorten(heard[0])) + with_context(call, heard[0])
    offer = call.state.get("agreed")
    if offer and not call.state.get("recorded"):
        call.state["asked"] = True
        found = call.gate.fence(agreed.proposal(said.answered(call)))
        if said.mark(found) == offer["mark"]:
            return QUESTION.format("agreed to", f'"{shorten(found)}"', "<the rule>")
    if call.state.get("secret"):
        call.state["asked"] = True
        name, where = call.state.get("env_name", ["ENV_NAME", ""])
        return SECRET_QUESTION.format(where, name)
    return ""
