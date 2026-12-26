import re

from precedent import lazy, said, topics

START = r"(?:^|[,;:]\s*|\b(?:and|but|so|also|please|we|you|should|must|then|ok|okay|btw)\s+)"
QUESTION = lazy.compile(
    r"^(?:why|what|how|who|where|which|when (?:do|does|did|is|are|will)|can|could|would|should (?:i"
    r"|we|it)|shall|do (?:you|we|i)|does|did|is|are|was|were|will|has|have you|any idea)\b",
    re.IGNORECASE,
)
IDLE = lazy.compile(
    r"\bnever ?mind\b|\bdon'?t (?:worry|forget|know|think|mind|care|see|understand|bother|need|have"
    r" to|want|like|get)\b|\bi (?:think|guess|wonder|suppose)\b|\bmaybe\b|\bperhaps\b|\bimo\b"
    r"|\bwait until\b|\b(?:it|this|that|which|he|she|they|test|tests|build)\s+(?:has |have )?"
    r"(?:always|never|only)\b",
    re.IGNORECASE,
)
FIRM = [
    lazy.compile(pattern, re.IGNORECASE)
    for pattern in (
        r"\b(?:from now on|going forward|from here on|henceforth|in (?:the )?future)\b",
        rf"{START}(?:always|never)\b",
        r"\bare (?:always|never)\b",
        r"\b(?:don'?t|do not|no)\b.*\b(?:ever|any ?more)\b",
        r"\bwe(?:'ve| have)?(?: all)? (?:agreed|decided|settled|switched|moved|standardi[sz]ed)\b",
        r"\bthe team (?:agreed|decided|uses|wants)\b",
        r"\b(?:rule|convention|policy|standard|house style)\s+(?:is|here)\b",
        r"\b(?:changed my mind|scratch that|go(?:ing)? back to|no longer)\b",
        r"\b(?:leave|don'?t|do not|keep|skip|freeze|avoid|hold|no)\b.*\buntil\b",
        r"\bfor the rest of (?:today|the day|the week|this week|the sprint)\b",
        r"\b(?:please |also |and |^)remember\b(?! (?:when|how|why))"
        r"|\bkeep (?:that|this|it) in mind\b"
        r"|\bnote (?:for later|to self|for next time)\b|\bfor (?:next time|later):"
        r"|\bwrite (?:that|this|it) down\b",
        r"\bfor (?:the )?(?:next|future|later) sessions?\b|\bwe(?:'ll| will) be using\b",
        r"\boff[- ]limits\b|\bhands off\b|\bappend-only\b|\bstay away from\b",
    )
]
PLACE = r"(?:[\w./-]+\s+){1,5}?"
LASTING = [
    lazy.compile(pattern, re.IGNORECASE)
    for pattern in (
        rf"{START}(?:don'?t|do not)\s+\w+",
        r"\bleave\b.+\balone\b",
        r"\bwe(?:'re| are) (?:using|on)\b|\b(?:in|on|for) this (?:repo\w*|project|codebase)\b",
        r"\bwe (?:use|prefer|follow|don'?t|write|keep|want|only|avoid|stick|name|put)\b",
        r"\blet'?s (?:use|go with|stick|switch|drop|keep|not|avoid|stop|standardi[sz]e|move to)\b",
        rf"{START}(?:use|write|put|name|keep|run|call)\b.+\b(?:instead of|rather than|not)\b",
        r"\bedit\b.+\binstead\b",
        rf"{START}(?:only\s+)?use\s+(?!an?\b|the\b|this\b|that\b).+\bfor\s+(?!the\b|this\b|that\b|it\b)",
        rf"{START}(?:prefer|avoid|stick (?:to|with)|stop \w+ing|no more)\b",
        r"^(?:all|every|each|any|no|only)\b.+\b(?:must|should|needs?|has to|have to|goes?|gets?|are"
        r"|is|edits?|may|can)\b",
        r"\b\w+s (?:should|must|are|live|belong|start|go)\b.+",
        r"\b(?:remember that|remember:|keep in mind|heads[- ]up|for the record)\b",
        rf"(?<!for )\b(?:every|each|all)\s+{PLACE}(?:starts?|ends?|begins?|opens?|closes?|has"
        r"|have|uses?|lives?|belongs?|returns?|includes?|requires?|carr(?:y|ies))\b",
        r"\b\w+s (?:begin|start|open|end|close) with\b",
        r"\bwe(?:'ve| have) (?:got )?(?:this|a) (?:thing|rule|habit|custom)\b"
        r"|\b(?:our|the team's) (?:habit|custom|rule|way)\b",
        rf"\b\w+s (?:in|under|inside|within) {PLACE}(?:needs?|requires?|starts?|ends?|has|have"
        r"|are|stay)\b",
        r"^when(?:ever)? (?:you|we|\w+ing)\b.+,",
        r"\b(?:is|are) (?:frozen|deprecated|generated)\b",
        r"\b(?:stays?|remains?) (?:frozen|locked|read-only)\b.*\b(?:until|till)\b",
        r"\b(?:asked|asks|wants?|wanted|requested|told)\s+(?:us|me|you|everyone|the team)\s+to\s+"
        r"(?:always|never|not|keep|stay|use|only)\b",
    )
]
STATE_OF_THINGS = lazy.compile(
    r"\b(?:tests?|builds?|checks?|pipelines?|jobs?) (?:is|are) (?:all )?(?:red|green|failing"
    r"|passing|flaky|back|up|down|done|running|stuck)\b",
    re.IGNORECASE,
)
TASKS = lazy.compile(
    r"^(?:please |now |ok,? |then )*(?:add|fix|write|create|implement|refactor|update|run|show|"
    r"explain|make|build|check|find|look|rename|delete|remove|move|test|debug|review|change|set up|"
    r"install|generate|give|tell|list|print|help|try|convert|replace|open|read|summari[sz]e)\b",
    re.IGNORECASE,
)
PASSING = lazy.compile(
    r"\b(?:(?<!from )now(?!\W*(?:$|not\b|on\b))|yet|for now|this time|this once|once|in this"
    r" (?:function|file|pr|commit|change|task|test|class|method)|for this|the second|the first)\b",
    re.IGNORECASE,
)
TROUBLE = lazy.compile(
    r"\b(?:fail\w*|errors?|bugs?|broken|wrong|crash\w*|slow|[45]\d\d)\b", re.IGNORECASE
)
UNIVERSAL = lazy.compile(r"(?:every|each|all)\b", re.IGNORECASE)
FAINT = lazy.compile(
    rf"(?<!for )\b(?:every|each)\s+(?!time|day)\w+|"
    rf"{START}(?:don'?t|do not|only|avoid|prefer)\b|\bmust\b|\bi(?:'d)? prefer\b",
    re.IGNORECASE,
)
QUOTED = lazy.compile(r"[\"“][^\"”]*[\"”]|`[^`]*`")


def is_idle(plain):
    return IDLE.search(plain) or (UNIVERSAL.match(plain) and TROUBLE.search(plain))


def strength(sentence):
    plain = QUOTED.sub("X", sentence)
    if sentence.endswith("?") or QUESTION.match(plain) or is_idle(plain):
        return None
    if STATE_OF_THINGS.search(plain):
        return None
    if topics.is_plain_choice(plain) or any(pattern.search(plain) for pattern in FIRM):
        return True
    lasting = any(pattern.search(plain) for pattern in LASTING)
    passing = PASSING.search(plain) or TASKS.match(plain) or re.search(r"\bi prefer\b", plain, re.I)
    if lasting and not passing:
        return True
    return False if lasting or FAINT.search(plain) else None


def statements(prompt):
    found = []
    for sentence in said.sentences(prompt):
        strong = strength(sentence)
        if strong is not None:
            found.append((sentence, strong))
    return found
