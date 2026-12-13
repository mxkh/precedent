import datetime
import re

from precedent import bans, derive, detect, ending, paths, said, subjects, topics, withhold, words
from precedent.privacy import person
from precedent.store import Refused, Rule, flat

PARTS = ("why", "where", "until", "replaces")
SPLIT = re.compile(rf"(?:\s*\|\s*|(?<=[.!?])\s+)({'|'.join(PARTS)})\s*:\s*", re.IGNORECASE)
LABEL = re.compile(
    r"^(?:(?:project|team|repo) )?(?:convention|rule|decision)\s*:\s*", re.IGNORECASE
)
EMPTY = {"not given", "none", "n/a", "unknown", "not stated", "-"}
MAX_LINE = 600
WITHHELD = (
    "A value in what was said looked like one used for getting in, so it is kept as [withheld] "
    "and the value itself is not stored."
)
TOO_SHORT = "One word is not a rule, so nothing was kept."
TOO_LONG = "This line is too long to keep: one sentence, with the reason after `| why:`, is enough."


def unquoted(text):
    if len(text) > 1 and text[0] == text[-1] and text[0] in "\"'":
        return text[1:-1].strip()
    return text


def parse_line(line):
    pieces = SPLIT.split(flat(line or ""))
    found = dict.fromkeys(PARTS, "")
    text = unquoted(pieces[0].strip())
    plain = LABEL.sub("", text)
    pathlike = re.match(r"\S*[/._`]", plain)
    found["text"] = plain if plain == text or pathlike else plain[:1].upper() + plain[1:]
    for key, value in zip(pieces[1::2], pieces[2::2]):
        given = unquoted(value.strip())
        found[key.lower()] = "" if given.casefold() in EMPTY else given
    return found


def refusal(call, line):
    line = withhold.redact(line)
    if len(line) > MAX_LINE:
        return TOO_LONG
    if call.gate.check(line) or any(call.gate.check(part) for part in parse_line(line).values()):
        return call.secret_refusal()
    if len(parse_line(line)["text"].split()) < 2:
        return TOO_SHORT
    return subjects.refusal(call, parse_line(line))


OWN_END = re.compile(
    r"^(?:it\s+)?(?:only\s+|just\s+)?(?:applies|is\s+valid|holds|lasts|is\s+in\s+force"
    r"|stays\s+in\s+force)?\s*(?:only\s+)?(?:until|till)\s+(?P<end>[^,;]+)(?:[,;]\s*(?P<rest>.*))?$",
    re.IGNORECASE,
)
UNTIL_TAIL = re.compile(r"[\s.]*\b(?:until|till)\s*:[^.]*\.?\s*$", re.IGNORECASE)
NAMES_AN_END = re.compile(r"\b(?:until|till)\b", re.IGNORECASE)


def echoes_reason(until, reasons):
    wanted = ending.event_stems(until)
    return bool(wanted) and any(
        NAMES_AN_END.search(reason) and wanted <= words.stems(reason)
        for reason in reasons
        if reason
    )


def build(call, line):
    parts = parse_line(line)
    text, named = said.attributed(parts["text"])
    written = text
    sentence = said.about(call, text)
    if sentence and detect.strength(sentence) is not None:
        for name in ("why", "where", "until"):
            if parts[name] and not said.mentions(call, parts[name]):
                parts[name] = ""
    today = datetime.date.today()
    own_end = OWN_END.match(parts["why"])
    if own_end and not parts["until"]:
        parts["until"] = own_end.group("end").strip(" .")
        parts["why"] = (own_end.group("rest") or "").strip(" .")
    if not parts["why"]:
        text, parts["why"] = derive.split_reason(text)
    spoken = derive.split_reason(sentence)[0]
    if derive.STARTS.search(spoken) and not derive.end(spoken, "", today)[0]:
        parts["until"] = ""
    found = [
        derive.end(item, until, today) for item, until in ((text, parts["until"]), (spoken, ""))
    ]
    until, until_date = next((item for item in found if item[0]), ("", ""))
    reasons = [parts["why"], derive.split_reason(sentence)[1]]
    if until and echoes_reason(until, reasons):
        until, until_date = "", ""
        text = UNTIL_TAIL.sub("", text)
    scope = derive.paths(text, parts["where"], call.root)
    if any(paths.is_secret_file(pattern) for pattern in [*scope, parts["where"]] if pattern):
        scope, parts["where"] = [], ""
    reason = parts["why"] or derive.reason(sentence)
    return Rule(
        text=text,
        reason=reason,
        who=said.fuller(
            next(filter(None, map(said.speaker, said.near(call, sentence))), ""),
            named or said.speaker(written) or said.speaker(parts["why"]),
        )
        or person(call.root),
        paths=scope,
        moment=derive.moment(text, parts["where"], scope),
        until=until,
        until_date=until_date,
        topic=plain_topic(call, text),
        ban=bans.dump(bans.compiled(text, call.root)),
    )


def plain_topic(call, text):
    topic = topics.subject(text)
    return "" if call.gate.check(topic) else topic


def describe(rule):
    parts = [f"Kept for later sessions: {rule.text}"]
    if rule.paths:
        parts.append(f"It applies to {', '.join(rule.paths)}.")
    elif rule.moment:
        parts.append(f"It applies when: {rule.moment}.")
    if rule.until:
        parts.append(f"It ends: {rule.until}.")
    if any(withhold.PLACEHOLDER in part for part in (rule.text, rule.reason, rule.until)):
        parts.append(WITHHELD)
    if rule.ban:
        parts.append("Breaking it is stopped from now on.")
    elif bans.is_prohibition(rule.text):
        parts.append("It is a reminder only: it is not enforced.")
    return " ".join(parts)


def inherit(rule, old, parts):
    if not topics.same_choice(old.text, rule.text):
        return
    rule.reason = rule.reason or old.reason
    if not (rule.paths or rule.moment or parts["where"]):
        rule.paths, rule.moment = old.paths, old.moment
    if not rule.until:
        rule.until, rule.until_date = old.until, old.until_date


KEPT_ALREADY = 'This is already kept, as the rule `{}`: "{}" Nothing new was added.'


FILLER_WORDS = re.compile(
    r"\b(?:must|should|shall|always|please|really|just|from now on|going forward|here|we|you"
    r"|our|convention|rule|project|again|ok|okay)\b",
    re.IGNORECASE,
)


def same_instruction(old, new):
    return topics.same_meaning(FILLER_WORDS.sub(" ", old), FILLER_WORDS.sub(" ", new))


def adds_to(rule, old):
    return any(
        getattr(rule, name) and getattr(rule, name) != getattr(old, name)
        for name in ("reason", "until", "moment")
    ) or bool(set(rule.paths) - set(old.paths))


def keep(call, line):
    line = withhold.redact(line)
    if not parse_line(line)["text"]:
        return ""
    try:
        built = build(call, line)
        replaced = subjects.replaced(call, parse_line(line))
        twin = next(
            (
                rule
                for rule in call.store.active()
                if (
                    same_instruction(rule.text, built.text) or (built.ban and rule.ban == built.ban)
                )
                and rule.id not in {old.id for old in replaced}
            ),
            None,
        )
        if twin and not adds_to(built, twin):
            return KEPT_ALREADY.format(twin.id, twin.text)
        replaced = [twin, *replaced] if twin else replaced
        if len(replaced) == 1:
            inherit(built, replaced[0], parse_line(line))
        rule = call.store.add(built)
        for old in replaced:
            call.store.end(old, "replaced by a newer rule", replaced_by=rule.id)
            ending.clear(call, old)
    except Refused as refused:
        if str(refused) == "linked-folder":
            return "Not kept: the .claude folder is a link that leads out of the project."
        return f"Not kept. {call.secret_refusal()}"
    call.state["seen"] = [*call.state.get("seen", []), rule.id]
    return subjects.describe(replaced) + describe(rule)
