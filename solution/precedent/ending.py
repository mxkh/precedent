import re
import subprocess

from precedent import derive, instructions, lazy, said, subjects, topics, words
from precedent.store import Rule, body_of, has_passed

DONE = lazy.compile(
    r"\b(?:merged|shipped|landed|done|finished|live|released|complete|completed|over|closed|gone"
    r"|deployed|launched|through|happened|in main|in production|(?:is|are) out|went out"
    r"|rolled out|passed|fixed"
    r"|resolved|signed|approved)\b",
    re.IGNORECASE,
)
NOT_YET = lazy.compile(
    r"\b(?:not|isn'?t|hasn'?t|aren'?t|won'?t|yet|until|once|when|after|before|if|soon|will"
    r"|almost|nearly)\b",
    re.IGNORECASE,
)
LIFTED = lazy.compile(
    r"\bno longer (?:applies|needed|holds|matters)\b|\b(?:drop|forget|remove|lift|end|cancel)\b"
    r"[^.]*\b(?:rule|said|ban|freeze|limit|convention)\b"
    r"|\b(?:can|may|ok to|okay to|fine to|free to)\b[^.]*\b(?:again|now)\b|\bis over\b",
    re.IGNORECASE,
)
WHY_CLAUSE = lazy.compile(
    rf"[,;(]|{words.DASH_BREAK}|\b(?:because|since|as|so|while|given|due to|for now)\b",
    re.IGNORECASE,
)
HAPPENS = lazy.compile(
    r"\b(?:merges?|ships?|lands?|finish(?:es)?|ends?|goes|go|gets?|happens?|is|are|be"
    r"|has|have|been|live|exists?|runs?|works?)\b",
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
ACTING = words.ACTING
LITERAL = topics.QUOTED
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
UNTIL_CLAUSE = lazy.compile(r"\b(?:until|till|because|since)\b.*", re.IGNORECASE | re.DOTALL)
DETAIL = lazy.compile(r"\s*(?:[-*]\s+)?(?:why|agreed|applies)\b", re.IGNORECASE)
START_BUDGET = 760
MAX_COMMITS = 200
FIELD_MARK, COMMIT_MARK = "\x1f", "\x1e"
TRUNK = lazy.compile(r"(?:[\w.-]+/)?(?:main|master|trunk|develop|development)")
REQUEST = lazy.compile(r"\((?:#|!)\d+\)\s*$|\bpull request #\d+|\bmerge (?:branch|request)\b", re.I)
NUMBER = lazy.compile(r"(?<![\w.])v?(\d+(?:\.\d+)*)(?![\w])")
ASIDE = set("for on about from until via in".split())
ADDS = lazy.compile(
    r"\b(?:add(?:s|ed)?|new|introduc\w+|implement\w*|launch\w*|ship\w*|enabl\w+|creat\w+|feat"
    r"|redesign\w*|(?:turn|switch|flip)\w* on|activat\w+|go(?:es)? live)\b",
    re.IGNORECASE,
)
REPAIRS = lazy.compile(
    r"\b(?:(?:hot)?fix(?:es|ed)?|correct\w*|repair\w*|resolv\w+|solv\w+|stop\w*|prevent\w*|avoid\w*"
    r"|clos\w+|handl\w+)\b",
    re.IGNORECASE,
)
REMOVES = lazy.compile(
    r"\b(?:remov\w+|drop\w*|delet\w+|swap\w*|replac\w+|retir\w+|kill\w*|get rid|rip out|sunset"
    r"|goodbye|bye)\b",
    re.IGNORECASE,
)
MOVES = lazy.compile(
    r"\b(?:mov\w+\b.*\b(?:to|into|onto|off)|migrat\w+|convert\w*|conversion|switch\w*|upgrad\w+|bump\w*"
    r"|port\w*|replac\w+|adopt\w*)\b",
    re.IGNORECASE,
)
ITSELF = lazy.compile("")
RENEWS = lazy.compile(
    r"\b(?:redesign\w*|rework\w*|overhaul\w*|restyl\w+|rebuil\w+|replac\w+|updat\w+|new)\b",
    re.IGNORECASE,
)
REWRITES = lazy.compile(r"\b(?:rewrit\w+|refactor\w*|rework\w*|restructur\w+)\b", re.IGNORECASE)
AROUND = lazy.compile(
    r"\b(?:tweak\w*|adjust\w*|polish\w*|typos?|copy|flag|sandbox|icons?|tests?|lint\w*)\b",
    re.IGNORECASE,
)
SPLITS = lazy.compile(
    r"\b(?:split\w*|extract\w*|separat\w+|spin|spun|carv\w+|mov\w+|pull\w* out)\b", re.IGNORECASE
)
RELEASES = lazy.compile(
    r"^\W*(?:v?\d|version\b)"
    r"|\b(?:releas\w+|publish\w*|ship\w*|tag|(?:bump|set)(?: the)? version)\b",
    re.IGNORECASE,
)
LEAVING = lazy.compile(r"\b(?:off|away from|rid of|without)\b", re.IGNORECASE)
TICKET = lazy.compile(
    r"(?:#|!|\b(?:pr|mr|pull request|merge request|issue|ticket)\s*#?)(\d+)\b", re.IGNORECASE
)
REVERTED = lazy.compile(r"^Revert \"(.+)\"")
CATCHES_UP = lazy.compile(r"^merge\b.*\b(?:main|master|trunk|develop)\b['\"]?\s+into\b", re.I)
BEGUN = lazy.compile(
    r"\b(?:wip|work in progress|draft|start(?:s|ed|ing)?|begin(?:s|ning)?|prepar(?:e|es|ing)"
    r"|prep|plan(?:s|ning)?|propos\w+|discuss\w*|sketch|spike|prototype|experiment|scaffold\w*"
    r"|revert\w*|undo|roll(?:s|ed|ing)? back|back out|todo|first (?:part|step|draft|pass)|part \d"
    r"|step \d|\d+/\d+|\d+ of \d+|behind a (?:\w+ )?flag|before|ahead of|towards?|partially"
    r"|half|follow-?ups?|reopen\w*"
    r"|adr|rfc|docs?)\b",
    re.IGNORECASE,
)
BRINGS_COMMITS = lazy.compile(
    r"\bgit\b[^;&|]*\b(?:pull|merge|rebase|fetch|commit|cherry-pick)\b|\bgh pr merge\b"
)
VAGUE = words.stems(
    "branch pr prs pull request ticket issue task work change changes feature story epic main "
    "master project repo whole entire everything part new old tagged weve ive theyve"
    " rid js legacy table"
)
KINDS = [
    (words.stems("fix fixes fixed hotfix bugfix bug patch repair"), REPAIRS),
    (words.stems("removal remove removed drop dropped rid gone delete deleted retire"), REMOVES),
    (words.stems("redesign redesigned rework reworked overhaul overhauled"), RENEWS),
    (words.stems("replace replaced swap swapped"), REMOVES),
    (words.stems("split extract extracted separate separated"), SPLITS),
    (words.stems("rewrite refactor refactoring"), REWRITES),
    (
        words.stems(
            "conversion convert upgrade upgraded switch switched move moved migration migrate"
            " migrated replacement rollout bump release version"
            " support"
        ),
        MOVES,
    ),
]
ANY_KIND = set().union(*(names for names, _ in KINDS))
SHOWN = 160


COMMAND_WORD = lazy.compile(r"^[-\"'`\[]|[=/\\$]|\.\w")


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
    return git_at(call.root, *arguments)


def git_at(root, *arguments):
    try:
        found = subprocess.run(
            ["git", *arguments],
            cwd=root,
            capture_output=True,
            text=True,
            timeout=3,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return []
    told = found.stdout.rstrip("\n")
    return told.split("\n") if told and found.returncode == 0 else []


def trunks(call):
    listed = git(call, "for-each-ref", "--format=%(refname:short)", "refs/heads", "refs/remotes")
    named = [name for name in listed if TRUNK.fullmatch(name)]
    return named or ["HEAD"]


def landed(call, since):
    if not re.fullmatch(r"\d{4}-\d\d-\d\d", since):
        return []
    form = f"--format={FIELD_MARK.join(('%s', '%P', '%b'))}{COMMIT_MARK}"
    limits = ("-n", str(MAX_COMMITS), f"--since={since}T00:00")
    text = "\n".join(git(call, "log", *limits, form, *trunks(call), "--"))
    rows = [row.strip("\n").split(FIELD_MARK) for row in text.split(COMMIT_MARK)]
    return [row for row in rows if len(row) == 3]


def spoken_stems(text):
    return words.stems(re.sub(r"[-_/':#]", " ", text))


def event(until):
    clause = WHY_CLAUSE.split(until, maxsplit=1)[0]
    tickets = {f"#{number}" for number in TICKET.findall(clause)}
    numbers = tickets or set(NUMBER.findall(clause))
    said_in = {word for word in event_stems(until) - VAGUE if not word.isdigit()}
    kinds = [verbs for names, verbs in KINDS if names & words.stems(clause)]
    if LEAVING.search(clause):
        kinds = [REMOVES]
    named = said_in - ANY_KIND
    if tickets:
        return set(), numbers, []
    if numbers and not named:
        return set(), numbers, [RELEASES]
    if re.search(r"\bnew\b", clause, re.IGNORECASE) and len(named) == 1 and not kinds:
        kinds = [ADDS, RENEWS]
    if not named and any(verbs in (RENEWS, REWRITES) for verbs in kinds):
        kinds = [ITSELF]
    return (named or said_in), numbers, kinds


def has_number(wanted, text):
    if wanted.startswith("#"):
        return wanted[1:] in TICKET.findall(text)
    return any(found == wanted or found.startswith(f"{wanted}.") for found in NUMBER.findall(text))


def is_aside(wanted, text):
    plain = re.sub(r"\bsupport for\b|\b(?:turn|switch|flip)\w* on\b", " ", text.casefold())
    spoken = re.findall(r"[\w']+", re.sub(r"[-_/:#]", " ", plain))
    at = next((at for at, word in enumerate(spoken) if words.stem(word) in wanted), 0)
    return bool(ASIDE.intersection(spoken[max(at - 3, 0) : at]))


def names_it(event, text, merge=False):
    wanted, numbers, kinds = event
    missing = wanted - spoken_stems(text)
    if missing or not all(has_number(item, text) for item in numbers):
        return False
    if merge:
        return True
    if not wanted:
        return not kinds or any(verbs.search(text) for verbs in kinds)
    if is_aside(wanted, text):
        return False
    if AROUND.search(text) and not any(AROUND.search(word) for word in wanted):
        return False
    if ITSELF in kinds:
        return not (
            REPAIRS.search(text) or REMOVES.search(text) or re.search(r"\bupdat", text, re.I)
        )
    if any(verbs.search(text) for verbs in kinds):
        return True
    if kinds and len(wanted) == 1:
        return False
    if len(wanted) == 1 and not numbers:
        return bool(ADDS.search(text))
    return not any(verbs in (REPAIRS, REMOVES, RENEWS) for verbs in kinds)


def tells(event, subject, parents, body):
    merge = len(parents.split()) > 1 or subject.casefold().startswith("merge ")
    if BEGUN.search(subject) or CATCHES_UP.match(subject):
        return False
    if names_it(event, subject, merge):
        return True
    said_in = body.splitlines() if merge or REQUEST.search(subject) else []
    return any(names_it(event, line) and not BEGUN.search(line) for line in said_in)


def evidence(call, rule):
    wanted = event(rule.until)
    rows = landed(call, rule.when) if any(wanted) else []
    undone = {match[1] for subject, _, _ in rows if (match := REVERTED.match(subject))}
    for subject, parents, body in rows:
        if (
            subject not in undone
            and tells(wanted, subject, parents, body)
            and not call.gate.certain(subject)
        ):
            return shorten(subject)
    return ""


def topic_of(rule):
    return rule.topic or topics.subject(rule.text) or "an earlier subject"


def ended_line(rule):
    return f"- The rule about {topic_of(rule)} no longer applies."


def offer(call, rule):
    subject = evidence(call, rule)
    if not subject:
        return ""
    call.state["offered"] = sorted({*call.state.get("offered", []), rule.id})
    end = "one question to the person settles it" if rule.ban else "the skill precedent:end ends it"
    return (
        f"The rule `{rule.id}` applies until: {shorten(rule.until)}. The git history "
        f'has "{subject}". If that is what it waits for, {end}.'
    )


def after_git(call):
    if not BRINGS_COMMITS.search(call.command) or call.event != "PostToolUse":
        return ""
    told = call.state.get("offered", [])
    waiting = [rule for rule in call.store.active() if rule.until and not rule.until_date]
    found = [offer(call, rule) for rule in waiting if rule.id not in told]
    return "\n".join(filter(None, found))


def at_start(call):
    ended, offered, waiting = [], [], []
    for rule in call.store.stored():
        if has_passed(rule.until_date):
            call.store.end(rule, "its date passed")
            clear(call, rule)
            ended.append(ended_line(rule))
        elif rule.until and not rule.until_date:
            waiting.append(f"- {shorten(rule.text)} Until: {shorten(rule.until)}.")
            offered += filter(None, [offer(call, rule)])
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
