import re

from precedent import agreed, derive, ending, lazy, paths, said, words

ONCE = lazy.compile(
    r"\b(?:override|overrule|ignore|bypass|lift|suspend|waive|break|skip|forget)\b[^.!?]{0,40}"
    r"\b(?:rules?|bans?|restrictions?|conventions?|limits?|policy|policies)\b"
    r"|\b(?:just |only )?(?:this|for this|that) (?:once|one time|time only|single time|one)\b"
    r"|\b(?:just|only) (?:once|this time|for now|today|this)\b|\bonce only\b"
    r"|(?:\b(?:as|just|only|is|it'?s|this) (?:an? )?one[- ](?:time|off)\b(?! \w+ing\b))"
    r"|\bone[- ](?:time|off) (?:exception|thing|only|override)\b"
    r"|\b(?:mak(?:e|ing)|grant\w*|allow|need|want|consider (?:this|it)|(?:this|it)(?:'s| is)|as)"
    r" (?:an?|one|this|the) (?:\w+ )?exception\b|\bexception (?:here|granted|this time|today|for"
    r" (?:this|me|today|now))\b|\bexceptionally\b|\bthis time\b|(?<=[.,;] )once\b"
    r"|\bi know\b[^.!?]{0,60}\b(?:rule|not|never|\w+n'?t|no)\b[^.!?]{0,60}\b(?:but|anyway|still"
    r"|go ahead)\b|\bonly (?:for )?now\b"
    r"|\b(?:just|only) (?:for|in) this\b|\bwon'?t happen again\b|\bdespite the (?:rule|ban)\b",
    re.IGNORECASE,
)
KNOWN = lazy.compile(r"\bi know\b[^.!?,;]*", re.IGNORECASE)
REFUSING = lazy.compile(
    r"\bnot even\b|\b(?:never|don'?t|do not|dont|must not|no)\b|\bnot\b(?! a problem)",
    re.IGNORECASE,
)
OFFERS = lazy.compile(
    r"\b(?:lift|override|overrule|exception|anyway|allow|suspend|bypass|despite|once|this time"
    r"|break the rule)\b",
    re.IGNORECASE,
)
ENDS = lazy.compile(
    r"\b(?:no longer|not any ?more|change of plan|changed my mind|scratch that|obsolete|outdated)\b"
    r"|\b(?:drop|remove|delete|end|lift|forget|cancel|revoke|retire)\w*\b[^.!?]{0,60}"
    r"\b(?:rules?|bans?|restrictions?|conventions?|policy)\b|/precedent:end\b",
    re.IGNORECASE,
)
ENDING = lazy.compile(
    r"\b(?:end|drop|remove|delete|lift|forget|cancel|revoke|retire|replace|change|loosen|relax"
    r"|scrap)(?:s|d|ed|ped|ing|ping)?\b",
    re.IGNORECASE,
)
STAYS = lazy.compile(
    r"\b(?:keep|stays?|remains?|leave|stand|not|don'?t|without|or)\b", re.IGNORECASE
)
POINTS = lazy.compile(r"\b(?:it|this|that|so)\b", re.IGNORECASE)
ASKING = words.stems(
    "should shall may can could want ready would like me go ahead ok okay fine good is are"
    " do does you agree proceed sound right alright please then now it this that so"
)
CHANGED = lazy.compile(
    r"\b(?:from now on|instead|over|allowed|(?:fine|ok(?:ay)?|free|good) to|is (?:fine|ok(?:ay)?)"
    r"|can|may|stop|switch(?:ed)?|moved?|now|done)\b",
    re.IGNORECASE,
)
READS = lazy.compile(r"\b(?:read|look|open|check|see|show|view|review|explain)\b", re.IGNORECASE)
WRITES = lazy.compile(
    r"\b(?:edit|change|touch|patch|hotpatch|fix|update|write|rewrite|add|remove|delete|modify|adjust"
    r"|tweak|bump|regenerate|overwrite|rename|move|override|lift|ignore|correct|replace|put|clean|clear|wipe|empty|purge|drop)\w*\b",
    re.IGNORECASE,
)
GENERAL = words.stems(
    "git npm yarn pnpm run edit touch change file files folder command script push commit use add"
    " rule rules plugin code sh py js ts src install test build start stop deploy"
)
FLAG_WORDS = {"-f": "force", "--force": "force", "--force-with-lease": "force"}


def tokens(text):
    text = re.sub(r"--force\S*|(?<!\S)-f\b", " force ", text)
    return words.tokens(re.sub(r"[-_/.:]", " ", text))


def stems(text):
    return {words.stem(word) for word in tokens(text)}


def keys(ban):
    kind, _, pattern = ban.partition(":")
    if kind == "run":
        parts = [FLAG_WORDS.get(part, part) for part in pattern.split()]
        found = stems(" ".join(parts))
        if parts[:1] == ["git"] and len(parts) > 2:
            return found - {"git", "commit"} or found
        return (found - stems("git npm yarn pnpm sh py js ts scripts script bin run")) or found
    if kind in ("push", "commit"):
        return stems(f"{kind} {pattern}")
    if kind == "package":
        return stems(pattern)
    fixed = [part for part in pattern.split("/") if part and "*" not in part]
    if fixed:
        name = fixed[-1].rsplit(".", 1)[0] if "." in fixed[-1][1:] else fixed[-1]
        return stems(name)
    return stems(pattern)


def names_place(ban, sentence, root):
    kind, _, pattern = ban.partition(":")
    if kind not in ("write", "change", "delete"):
        return False
    return any(paths.matches(pattern, token) for _, token, _ in derive.path_tokens(sentence, root))


def only_reads(ban, sentence):
    writes = ban.startswith(("write:", "change:", "delete:"))
    return writes and bool(READS.search(sentence)) and not WRITES.search(sentence)


def names_ban(ban, sentence, root):
    wanted = keys(ban)
    if only_reads(ban, sentence):
        return False
    if names_place(ban, sentence, root):
        return True
    if ban.startswith(("write:", "change:", "delete:")) and not WRITES.search(sentence):
        return False
    return bool(wanted) and wanted <= stems(sentence)


def names_rule(rule, sentence):
    plain = rule.id.replace("-", " ")
    if rule.id in sentence or plain in " ".join(words.tokens(sentence)):
        return True
    own = words.stems(rule.text)
    return len(own) > 1 and len(own & words.stems(sentence)) / len(own) >= 0.8


def refuses(sentence):
    return bool(REFUSING.search(ONCE.sub(" ", KNOWN.sub(" ", sentence))))


def scopes(prompt):
    spoken = said.sentences(prompt)
    for at, sentence in enumerate(spoken):
        if not ONCE.search(sentence) or sentence.endswith("?") or refuses(sentence):
            continue
        near = [*spoken[max(at - 1, 0) : at], *spoken[at + 1 : at + 2]]
        yield sentence, " ".join([sentence, *(part for part in near if not refuses(part))])


def proposed(call, prompt, offers):
    if not agreed.is_yes(prompt):
        return "", ""
    found = said.sentences(said.answered(call))
    last = max((at for at, part in enumerate(found) if part.endswith("?")), default=-1)
    if last < 0:
        return "", ""
    question = found[last]
    before = found[last - 1] if last and not found[last - 1].endswith("?") else ""
    bare = not words.stems(question) - ASKING
    if offers.search(question):
        return question, f"{before} {question}" if POINTS.search(question) else question
    return (question, f"{before} {question}") if bare and offers.search(before) else ("", "")


def questions(call, prompt):
    question, asked = proposed(call, prompt, OFFERS)
    if question:
        yield question, asked


def tail(ban):
    kind, _, pattern = ban.partition(":")
    parts = pattern.split()
    if kind != "run" or len(parts) < 3 or any(part.startswith("-") for part in parts):
        return set()
    return stems(parts[-1]) - GENERAL


def named_in(scope, banned, root):
    every = [(rule, ban) for rule, found in banned for ban in found]
    named = [
        [rule.id, ban]
        for rule, ban in every
        if names_ban(ban, scope, root) or names_rule(rule, scope)
    ]
    ends = [[rule.id, ban] for rule, ban in every if tail(ban) and tail(ban) <= stems(scope)]
    return named or (ends if len(ends) == 1 else [])


def lifted(call, prompt, banned):
    found = []
    for sentence, wider in [*scopes(prompt), *questions(call, prompt)]:
        found += named_in(sentence, banned, call.root) or named_in(wider, banned, call.root)
    return [item for at, item in enumerate(found) if item not in found[:at]]


def changes(rule, sentence):
    if ENDS.search(sentence):
        return True
    if REFUSING.search(sentence) or not CHANGED.search(sentence):
        return False
    return bool(REFUSING.search(rule.text)) or not words.stems(rule.text) <= words.stems(sentence)


def named(call, rule, sentence):
    return names_rule(rule, sentence) or any(
        names_ban(ban, sentence, call.root) for ban in rule.ban.split(" ;; ")
    )


def said_since(call, rule):
    spoken = said.spoken(call)
    stated = [
        at
        for at, sentence in enumerate(spoken)
        if REFUSING.search(sentence) and not ENDS.search(sentence) and named(call, rule, sentence)
    ]
    return spoken[stated[-1] + 1 :] if stated else spoken


def person_ended(call, rule):
    for sentence in said_since(call, rule):
        if rule.until and ending.reports(rule.until, sentence):
            return True
        if changes(rule, sentence) and (
            ending.lifts(rule, sentence) or named(call, rule, sentence)
        ):
            return True
    prompt = next(iter(reversed(said.heard(call))), "")
    question, asked = proposed(call, prompt, ENDING)
    plain = re.sub(r"[\"\u201c'`][^\"\u201d'`]*[\"\u201d'`]", " ", question).replace(rule.text, " ")
    return bool(question) and not STAYS.search(plain) and names_rule_loosely(call, rule, asked)


def names_rule_loosely(call, rule, asked):
    return named(call, rule, asked) or rule.text.rstrip(".").casefold() in asked.casefold()


def person_replaced(call, rule, text):
    return any(
        words.coverage(text, sentence) >= 0.5 and not REFUSING.search(sentence)
        for sentence in said_since(call, rule)
    )
