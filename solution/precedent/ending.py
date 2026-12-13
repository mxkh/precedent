import re
import subprocess

from precedent import derive, instructions, said, subjects, topics, words
from precedent.store import Rule, body_of, has_passed

DONE = re.compile(
    r"\b(?:merged|shipped|landed|done|finished|live|released|complete|completed|over|closed|gone"
    r"|deployed|launched|through|happened|in main|in production|(?:is|are) out|went out"
    r"|rolled out|passed|fixed"
    r"|resolved|signed|approved)\b",
    re.IGNORECASE,
)
NOT_YET = re.compile(
    r"\b(?:not|isn'?t|hasn'?t|aren'?t|won'?t|yet|until|once|when|after|before|if|soon|will"
    r"|almost|nearly)\b",
    re.IGNORECASE,
)
LIFTED = re.compile(
    r"\bno longer (?:applies|needed|holds|matters)\b|\b(?:drop|forget|remove|lift|end|cancel)\b"
    r"[^.]*\b(?:rule|said|ban|freeze|limit|convention)\b"
    r"|\b(?:can|may|ok to|okay to|fine to|free to)\b[^.]*\b(?:again|now)\b|\bis over\b",
    re.IGNORECASE,
)
WHY_CLAUSE = re.compile(
    rf"[,;(]|{words.DASH_BREAK}|\b(?:because|since|as|so|while|given|due to|for now)\b",
    re.IGNORECASE,
)
HAPPENS = re.compile(
    r"\b(?:merges?|ships?|lands?|finish(?:es)?|ends?|goes|go|gets?|happens?|is|are|be"
    r"|has|have|been|live)\b",
    re.IGNORECASE,
)
NOTE = (
    "The person's message may mean that a rule of this project has ended. Rule "
    "`{}`: {} It applies until: {}. If that has happened, the skill precedent:end called with "
    "`{} | why: {}` ends it."
)
LIFT_NOTE = (
    "The person's message may lift a rule of this project. Rule `{}`: {} If it does, the skill "
    "precedent:end called with `{} | why: the person lifted it` ends it."
)
QUESTION = (
    "The person's message may have ended the rule `{}`, and it still applies to later sessions. If "
    "it has ended, the skill precedent:end called with that name ends it. If not, one sentence "
    "saying so is enough."
)
WAITING = (
    "These rules of the project last until something happens. When the person says it has, "
    "the skill precedent:end ends the rule:"
)
ENDED = (
    "These rules of the project have ended and are not followed any more, even where earlier "
    "commits or files still follow them. Only their topic is named here:"
)
ACTING = set(
    "use used uses using keep keeps leave leaves touch run runs avoid make add write put call "
    "change edit edits prefix end start skip answer reply say prefer stop never always "
    "don't dont do does not no only must should please be is are was were the a an to of for "
    "with in on at by from into and or but as it its this that these those all any every each "
    "alone directly again first ever anymore here there our your my their we you they".split()
)
LITERAL = re.compile(
    r"\[[^\]]*\]|`[^`]*`|\"[^\"]*(?:\"|$)|(?<!\w)'[^']*'(?!\w)|\([^)]*\)|\S*[=$\\]\S*|(?<!\S)-\S*"
)
CLEARED = " Its copy in {} was removed."
STILL_THERE = (
    ' {} still says "{}" Removing that line with an Edit ends it there too: Claude Code asks the '
    "person to approve the Edit itself."
)
LINE_NOTE = (
    'The person\'s message may end what {} says: "{}" If so, it stays in force for every later '
    "session until that line is removed with an Edit, which Claude Code asks the person to approve."
)
NO_RULE = "No kept rule has that name."
UNTIL_CLAUSE = re.compile(r"\b(?:until|till|because|since)\b.*", re.IGNORECASE | re.DOTALL)
DETAIL = re.compile(r"\s*(?:[-*]\s+)?(?:why|agreed|applies)\b", re.IGNORECASE)
START_BUDGET = 760
SHOWN = 160


COMMAND_WORD = re.compile(r"^[-\"'`\[]|[=/\\$]|\.\w")


def without_commands(text):
    plain = re.sub(r"`[^`]*`|\[[^\]]*\]|\"[^\"]*\"|(?<!\w)'[^']*'(?!\w)", " \u2026 ", text)
    kept = ["\u2026" if COMMAND_WORD.search(word) else word for word in plain.split()]
    return re.sub(r"\u2026(?:\s+\u2026)+", "\u2026", " ".join(kept))


def shorten(text):
    return text if len(text) <= SHOWN else f"{text[: SHOWN - 3].rstrip()}..."


def event_stems(until):
    subject = WHY_CLAUSE.split(until, maxsplit=1)[0]
    return words.stems(HAPPENS.sub(" ", DONE.sub(" ", subject)))


def reports(until, sentence):
    wanted = event_stems(until)
    if not wanted or not DONE.search(sentence) or NOT_YET.search(sentence):
        return False
    return len(wanted & words.stems(sentence)) / len(wanted) >= 0.5


def lifts(rule, sentence):
    return bool(LIFTED.search(sentence)) and len(words.shared(rule.text, sentence)) >= min(
        2, len(words.stems(rule.text))
    )


def lifts_loosely(rule, sentence):
    named = re.search(r"\b(?:rule|said)\b", sentence, re.IGNORECASE)
    return bool(named and LIFTED.search(sentence) and words.shared(rule.text, sentence))


def with_prompt(call, prompt):
    call.state["ending"] = []
    parts = []
    plain = [part for part in said.sentences(prompt) if not part.endswith("?")]
    for rule in call.store.active() if plain else []:
        if rule.until and any(reports(rule.until, part) for part in plain):
            until = shorten(rule.until)
            parts.append(NOTE.format(rule.id, shorten(rule.text), until, rule.id, until))
        elif any(lifts(rule, part) or lifts_loosely(rule, part) for part in plain):
            parts.append(LIFT_NOTE.format(rule.id, shorten(rule.text), rule.id))
        else:
            continue
        call.state["ending"].append(rule.id)
    for name, line in subjects.written_lines(call) if plain else []:
        written = Rule(text=line)
        until = derive.UNTIL.search(line)
        over = until and any(reports(until.group("end"), part) for part in plain)
        if (over or any(lifts(written, part) for part in plain)) and not call.gate.check(line):
            parts.append(LINE_NOTE.format(name, shorten(line)))
    return "\n".join(parts[:2])


def is_copy(rule, line):
    text = subjects.statement(line)
    found = words.stems(text)
    core = words.stems(UNTIL_CLAUSE.sub("", rule.text)) or words.stems(rule.text)
    whole = words.stems(f"{body_of(rule)} {rule.until_date} applies why agreed")
    same_way = bool(topics.NEGATION.search(text)) == bool(topics.NEGATION.search(rule.text))
    return len(core) > 1 and core <= found <= whole and same_way


def copy_lines(rule):
    inside = False

    def is_bad(line):
        nonlocal inside
        whole = words.stems(f"{body_of(rule)} applies why agreed")
        detail = inside and DETAIL.match(line) and words.stems(line) <= whole
        inside = bool(detail) or is_copy(rule, line)
        return inside

    return is_bad


def clear(call, rule):
    files = [
        name
        for name in instructions.find(call.root)
        if instructions.remove_lines(call.root, name, copy_lines(rule))
    ]
    return CLEARED.format(", ".join(files)) if files else ""


def left(call, rule):
    for name, line in subjects.written_lines(call):
        if topics.similar(line, rule.text) and not call.gate.check(line):
            return STILL_THERE.format(name, shorten(line))
    return ""


def question(call):
    waiting = call.state.get("ending", [])
    active = {rule.id for rule in call.store.active()}
    still = [name for name in waiting if name in active]
    call.state["ending"] = []
    return QUESTION.format(still[0]) if still else ""


def git(call, *arguments):
    try:
        found = subprocess.run(
            ["git", *arguments],
            cwd=call.root,
            capture_output=True,
            text=True,
            timeout=3,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return []
    return found.stdout.splitlines() if found.returncode == 0 else []


def merged_names(call, since):
    subjects = git(call, "log", "--merges", "-n", "50", f"--since={since}T00:00", "--format=%s")
    return subjects if re.fullmatch(r"\d{4}-\d\d-\d\d", since) else []


def evidence(call, rule):
    wanted = event_stems(rule.until)
    for subject in merged_names(call, rule.when) if wanted else []:
        spoken = words.stems(re.sub(r"[-_/']", " ", subject))
        if wanted <= spoken and not call.gate.check(subject):
            return shorten(subject)
    return ""


def topic_of(rule):
    tokens = re.findall(r"\w[\w'./-]*", LITERAL.sub(" ", rule.text))
    kept = [token.rstrip(".") for token in tokens if token.casefold() not in ACTING]
    return " ".join(kept[:3]) or rule.topic or "an earlier subject"


def ended_line(rule):
    return f"- The rule about {topic_of(rule)} no longer applies."


def at_start(call):
    ended, offered, waiting = [], [], []
    for rule in call.store.stored():
        if has_passed(rule.until_date):
            call.store.end(rule, "its date passed")
            clear(call, rule)
            ended.append(ended_line(rule))
        elif rule.until and not rule.until_date:
            waiting.append(f"- {shorten(rule.text)} Until: {shorten(rule.until)}.")
            subject = evidence(call, rule)
            if subject:
                offered.append(
                    f"The rule `{rule.id}` applies until: {shorten(rule.until)}. The git history "
                    f'has "{subject}". If that is it, the skill precedent:end ends the rule.'
                )
    parts = [*([ENDED, *ended] if ended else []), *offered]
    parts += [WAITING, *waiting] if waiting else []
    text = ""
    for part in parts:
        longer = f"{text}\n{part}".strip()
        text = longer if len(longer) <= START_BUDGET else text
    return text


def named(call, line):
    name = line.split("|")[0].strip().strip("`\"'")
    exact = call.store.find(name)
    if exact:
        return exact
    ranked = [(words.coverage(name, rule.text), rule.id, rule) for rule in call.store.active()]
    best = max(ranked, default=(0, "", None))
    return best[2] if best[0] >= 0.5 else None


def refusal(call, line):
    if call.gate.check(line):
        return call.secret_refusal()
    if not named(call, line):
        wanted = line.split("|")[0].replace("-", " ").replace("_", " ")
        for name, text in subjects.written_lines(call):
            if words.coverage(wanted, text) >= 0.6 and not call.gate.check(text):
                return NO_RULE + STILL_THERE.format(name, shorten(text))
        names = ", ".join(rule.id for rule in call.store.active()[:8]) or "none"
        return f"{NO_RULE} Active rules: {names}."
    return ""


def finish(call, line):
    rule = named(call, line)
    if not rule:
        return ""
    match = re.search(r"\|\s*why\s*:\s*(.+)", line, re.IGNORECASE)
    unlabelled = line if words.stems(line) - words.stems(rule.text) else "not given"
    call.store.end(rule, match.group(1) if match else unlabelled[:200])
    ended = f"The rule about {topic_of(rule)} has ended. It no longer applies, in this session too."
    return ended + clear(call, rule) + left(call, rule)
