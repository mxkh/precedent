import hashlib
import json
import os
import re

from precedent import lazy, words

MAX_SENTENCES = 40
MAX_LENGTH = 400
PASTE_LENGTH = 1500
MAX_TRANSCRIPT = 4_000_000
PASTED = lazy.compile(r"<pasted_content\b.*?(?:</pasted_content[^>]*>|\Z)", re.DOTALL)
FENCE = lazy.compile(r"```.*?(?:```|\Z)", re.DOTALL)
QUOTE_LINE = lazy.compile(r"^\s*>.*$", re.MULTILINE)
TAGGED = lazy.compile(
    r"<(system-reminder|task-notification|local-command-stdout|local-command-stderr"
    r"|local-command-caveat|bash-stdout|bash-stderr)\b.*?(?:</\1>|\Z)",
    re.DOTALL,
)
NOTICE = lazy.compile(
    r"\[SYSTEM NOTIFICATION\b.*?(?:</task-notification>|(?=<task-notification)|\Z)", re.DOTALL
)
BOUNDARY = lazy.compile(r"(?<=[.!?])[\"')]*\s+(?=\S)|\n+")


def own_words(prompt):
    for pattern in (TAGGED, NOTICE, PASTED, FENCE, QUOTE_LINE):
        prompt = pattern.sub("\n", prompt)
    return prompt


def without_notices(prompt):
    return NOTICE.sub("\n", TAGGED.sub("\n", prompt))


def sentences(prompt):
    parts = BOUNDARY.split(own_words(prompt))
    cleaned = (re.sub(r"^(?:[-*•]|\d+[.)])\s+", "", part.strip()) for part in parts)
    return [part for part in cleaned if len(part) <= PASTE_LENGTH and re.search(r"\w", part)]


def texts(message):
    content = message.get("content") if isinstance(message, dict) else None
    if isinstance(content, str):
        yield content
    for part in content if isinstance(content, list) else []:
        if isinstance(part, dict) and part.get("type") == "text":
            yield str(part.get("text", ""))


def rows(path):
    try:
        with open(path, "rb") as file:
            file.seek(max(0, os.path.getsize(path) - MAX_TRANSCRIPT))
            lines = file.read().splitlines()
    except OSError:
        return
    for line in lines:
        try:
            row = json.loads(line)
        except ValueError:
            continue
        if isinstance(row, dict) and not row.get("isMeta") and not row.get("isSidechain"):
            yield row


def prompts(path):
    for row in rows(path):
        if row.get("type") == "user":
            yield from texts(row.get("message"))


def answered(call):
    before, current, asked = [], [], ""
    for row in rows(str(call.payload.get("transcript_path") or "")):
        found = [text for text in texts(row.get("message")) if text.strip()]
        if row.get("type") == "user" and found:
            before, current, asked = current, [], found[0]
        elif row.get("type") == "assistant":
            current.extend(found)
    prompt = str(call.payload.get("prompt") or "")
    unrecorded = call.event == "UserPromptSubmit" and (asked.strip() != prompt.strip() or current)
    found = current if unrecorded else before
    return found[-1] if found else ""


def heard(call):
    if "heard" not in call.read:
        found = list(prompts(str(call.payload.get("transcript_path") or "")))
        found.append(str(call.payload.get("prompt") or ""))
        call.read["heard"] = [part for prompt in found for part in sentences(prompt)]
    return call.read["heard"]


def spoken(call):
    if "spoken" not in call.read:
        found = [part for part in heard(call) if len(part) <= MAX_LENGTH]
        recent = list(dict.fromkeys(reversed(found)))[MAX_SENTENCES - 1 :: -1]
        call.read["spoken"] = [part for part in recent if not call.gate.check(part)]
    return call.read["spoken"]


def mark(text):
    return hashlib.sha256(text.encode()).hexdigest()[:3]


def marks(text):
    return sorted({mark(stem) for stem in words.stems(text)})


def overlap(part, whole):
    return len(set(part) & set(whole)) / len(part) if part else 0.0


def about(call, text):
    bare = re.sub(r"\([^)]*\)|\"[^\"]*\"", " ", text)
    ranked = [
        (max(words.coverage(text, sentence), words.coverage(bare, sentence)), sentence)
        for sentence in spoken(call)
    ]
    best, sentence = max(ranked, default=(0, ""))
    return sentence if best >= 0.5 else ""


def mentions(call, text):
    return bool(words.shared(text, " ".join(spoken(call))))


GROUP = r"[Tt]he\s+[\w-]+\s+(?:team|squad|group|guild|leads|owners)"
NAME = (
    rf"(?:{GROUP}|[A-Z]{{2,}}\s+\([A-Z][a-z]+\)|[A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)"
    r"(?:\s+(?:from|at|of|on)\s+(?:the\s+)?[A-Za-z][\w-]*(?:\s+team)?)?"
)
SPEAKER = (
    lazy.compile(
        rf"(?P<who>{NAME})\s+(?:has\s+|have\s+)?(?:decided|agreed|chose|picked|settled|insisted"
        r"|asked|wants|said|says|notes|explained|prefers|signed off|ruled|requested)\b"
    ),
    lazy.compile(
        r"\b(?:[Pp]er|[Aa]ccording to|[Aa]greed with|[Dd]ecided by|[Aa]greed by|[Aa]sked by"
        r"|[Rr]equested by|[Ww]anted by"
        r"|[Aa]fter (?:a |some )?(?:chat|call|talk|talking|meeting|sync) with)\s+"
        r"(?:(?:our|my|the|their|a|an)\s+(?:[a-z][\w'-]*\s+){0,2}?(?:[A-Z]{2,4}\s+)?)?"
        rf"(?P<who>{NAME})"
    ),
)
NOT_A_NAME = set(
    "we you they he she it this that everyone everybody nobody someone somebody i us "
    "here there then now also so and but".split()
)


FILLER = set(
    "apparently honestly basically so well also actually anyway btw fyi ok okay yes then now and "
    "but our my his her their".split()
)
ATTRIBUTION = lazy.compile(
    r"[\s.,;(]*\b(?:[Rr]equested|[Aa]sked|[Ww]anted|[Dd]ecided|[Aa]greed|[Ss]tated|[Ss]aid"
    r"|[Ss]uggested|[Pp]roposed|[Rr]equired)\s+by\s+"
    rf"(?:(?:our|my|the|their|a|an)\s+(?:[a-z][\w-]*\s+){{0,2}}?)?(?P<who>{NAME})"
    r"(?:\s*\([^)]*\))?\)?"
)


def person_only(who):
    who = " ".join(who.split())
    grouped = re.fullmatch(r"([A-Z]{2,})\s+\(([A-Z][a-z]+)\)(.*)", who)
    if grouped:
        return f"{grouped[2]} from {grouped[1]}{grouped[3]}"
    parts = who.split()
    while len(parts) > 1 and parts[0].casefold() in FILLER:
        parts = parts[1:]
    return " ".join(parts)


def attributed(text):
    match = ATTRIBUTION.search(text)
    if not match:
        return text, ""
    lead = re.match(r"[\s.,;(]*", match.group(0)).group(0)
    rest = text[match.end() :]
    joint = ". " if "." in lead else "; " if ";" in lead else ""
    rest = rest.lstrip(" ;,") if joint else rest
    left = f"{text[: match.start()]}{joint}{rest}".strip()
    left = re.sub(r"\s+([.;,])", r"\1", left)
    left = re.sub(r"\.{2,}", ".", left)
    if match.group(0).lstrip(" .,;").startswith("(") and not match.group(0).endswith(")"):
        left = re.sub(r"\)(\.?)$", r"\1", left)
    return left, person_only(match.group("who"))


def fuller(talk, rule):
    if not talk:
        return rule
    if not rule or rule in talk or talk.split()[0] == rule.split()[0]:
        return talk
    return rule


SAYS = lazy.compile(
    rf"^(?P<who>{NAME})\s+(?:says|said|notes|noted|explains|explained|mentioned|points out)"
    r"(?:\s+that)?\s+(?P<clause>.+)$"
)


def without_teller(sentence):
    match = SAYS.match(sentence.strip())
    return match.group("clause") if match else sentence


def near(call, sentence):
    heard_here = spoken(call)
    if sentence not in heard_here:
        return [sentence]
    at = heard_here.index(sentence)
    return [sentence, *heard_here[at + 1 : at + 3], *heard_here[max(at - 1, 0) : at]]


def speaker(sentence):
    for pattern in SPEAKER:
        for match in pattern.finditer(sentence or ""):
            who = person_only(match.group("who"))
            if who.split()[0].casefold() in NOT_A_NAME:
                continue
            return "the" + who[3:] if who.startswith("The ") else who
    return ""
