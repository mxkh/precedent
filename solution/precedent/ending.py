import datetime
import re
import subprocess

from precedent import said, words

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
START_BUDGET = 760
SHOWN = 160


def shorten(text):
    return text if len(text) <= SHOWN else f"{text[: SHOWN - 3].rstrip()}..."


def has_passed(date):
    try:
        return datetime.date.fromisoformat(date) < datetime.date.today()
    except ValueError:
        return False


def event_stems(until):
    plain = DONE.sub(" ", until)
    return words.stems(plain)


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
    return "\n".join(parts[:2])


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


def at_start(call):
    ended, offered = [], []
    for rule in call.store.active():
        if has_passed(rule.until_date):
            call.store.end(rule, "its date passed")
            ended.append(f"- {shorten(rule.text)}")
        elif rule.until and not rule.until_date:
            subject = evidence(call, rule)
            if subject:
                offered.append(
                    f"The rule `{rule.id}` applies until: {shorten(rule.until)}. The git history "
                    f'has "{subject}". If that is it, the skill precedent:end ends the rule.'
                )
    parts = []
    if ended:
        parts.append("These rules of the project have ended and no longer apply:")
        parts += ended
    text = ""
    for part in [*parts, *offered]:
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
        names = ", ".join(rule.id for rule in call.store.active()[:8]) or "none"
        return f"No active rule has that name. Active rules: {names}."
    return ""


def finish(call, line):
    rule = named(call, line)
    if not rule:
        return ""
    match = re.search(r"\|\s*why\s*:\s*(.+)", line, re.IGNORECASE)
    unlabelled = line if words.stems(line) - words.stems(rule.text) else "not given"
    call.store.end(rule, match.group(1) if match else unlabelled[:200])
    return f'The rule "{shorten(rule.text)}" has ended. It no longer applies, in this session too.'
