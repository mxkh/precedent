import re

from precedent import detect, lazy, said, words

YES_WORDS = set(
    "yes yep yeah yup yea ya yah y sure ok okay okey k kk right correct exactly agreed agree"
    " absolutely definitely certainly totally please do go ahead sounds sound good great perfect"
    " fine nice cool works lgtm deal approved approve confirmed confirm love like true indeed makes"
    " sense idea call plan lets yess def adopt course why alright aye amen done"
    " \u0442\u0430\u043a \u0434\u0430"
    " \u0430\u0433\u0430 \u0434\u043e\u0431\u0440\u0435 \u0434\u0430\u0432\u0430\u0439"
    " \u0437\u0432\u0456\u0441\u043d\u043e \u0437\u0433\u043e\u0434\u0435\u043d"
    " \u0437\u0433\u043e\u0434\u043d\u0430 \u0445\u043e\u0440\u043e\u0448\u043e"
    " \u043a\u043e\u043d\u0435\u0447\u043d\u043e s\u00ed si dale vale claro oui ja jawohl genau"
    " klar gerne tak dobrze jasne sim s\u00ec va bene d'accord evet tamam parfait"
    " natuurlijk prima".split()
)
OPENING = lazy.compile(
    r"^(?:(?:oh|ah|haha|hm+|well|and|def)[ ,]+)*"
    r"(?:y(?:es+|ep|eah|up|ea|a|ah)?|sure|ok(?:ay|ey)?|kk?"
    r"|right|correct|exactly|agreed?|absolutely|definitely|certainly|totally|please do"
    r"|do (?:it|that|so)"
    r"|go (?:ahead|for it|with (?:it|that))|sounds? (?:good|great|fine|right|like a plan)|good"
    r"|great|perfect|fine|nice|cool|lgtm|deal|approved?|confirmed?|love it"
    r"|i (?:agree|like (?:it|that))"
    r"|that(?:'?s| is) (?:ok|okay|fine|good|right|correct|great|perfect|a good idea)|that works"
    r"|works for me|makes sense|let'?s (?:do|go|adopt|use|keep|take|try|make)|of course|why not"
    r"|aye|alright|true|indeed"
    r"|adopt|please|i want (?:that|it|this)|(?:they|we|it|you|that|this) (?:do|does|should|must)"
    r"|(?:the )?(?:1st|2nd|3rd|first|second|third|former|latter)(?: one| option)?"
    r"|by all means|\d+ ?% (?:yes|agreed?)|fair(?: enough)?"
    r"|go(?:ing|es)? (?:with|for) (?:it|that|this)"
    r"|(?:that|this)(?:'?s| is| will be) (?:the|our|a) (?:rule|standard|convention|policy|plan|way)"
    r"|make (?:it|that|this) (?:a|the|our) (?:rule|standard|convention|policy|default|habit)"
    r"|\u0442\u0430\u043a|\u0434\u0430|\u0430\u0433\u0430|\u0434\u043e\u0431\u0440\u0435"
    r"|\u0434\u0430\u0432\u0430\u0439|\u0437\u0432\u0456\u0441\u043d\u043e"
    r"|\u0437\u0433\u043e\u0434\w+|\u0445\u043e\u0440\u043e\u0448\u043e"
    r"|\u043a\u043e\u043d\u0435\u0447\u043d\u043e|s\u00ed|si|dale|vale|claro|oui|ja|genau|klar|gerne"
    r"|tak|dobrze|jasne|sim|s\u00ec|va bene|d'accord|evet|tamam|parfait|natuurlijk|prima)(?!\w)",
    re.IGNORECASE,
)
MARKS = lazy.compile("[\U0001f44d\u2705\U0001f44c\U0001f64c\U0001f4af\U0001f197\u2714]")
REFUSES = lazy.compile(
    r"\b(?:no|nope|nah|not|don'?t|do not|never ?mind|wait|hold on|stop|but|except|instead|rather"
    r"|later|maybe|unless|however|actually|\u043d\u0456|\u043d\u0435\u0442|\u0430\u043b\u0435)\b",
    re.IGNORECASE,
)
SPARE = 3
LAST_WORD = lazy.compile(
    r"[,;:.!\u2013\u2014-]\s*(?:y(?:es+|ep|eah|up)|sure|ok(?:ay)?|agreed|please|\u0442\u0430\u043a)\W*$",
    re.IGNORECASE,
)

ASKS_FOR = (
    r"(?:(?:so|then|ok|okay|and|also)[, ]+)?(?:(?:do you |would you )?(?:want|like) me to"
    r"|(?:should|shall|can|may|could) i|ready (?:to|for)|i(?:'ll| can| could| will| would)|let me"
    r"|is it ok(?:ay)? (?:if i|to)|ok(?:ay)? (?:if i|to)|mind if i)"
)
SINGLE = lazy.compile(
    rf"\b{ASKS_FOR}\s+(?:now |just |also |go ahead and |quickly |then )*(?:add|fix|write|create"
    r"|implement|refactor|update|run|re-?run|show|explain|make|build|check|find|look|rename|delete"
    r"|remove|move|test|debug|review|change|set up|install|generate|give|list|print|try|convert"
    r"|replace|open|read|summari[sz]e|deploy|start|merge|push|commit|send|rebase|revert|restart"
    r"|retry|undo|skip|take|swap|translate|reply"
    r"|clean|bump|proceed|continue|go on|do|apply|post|publish|tag|close|draft|squash|split|roll"
    r"|copy|download|upload|kill|clear|drop|regenerate|reformat|format|sort|extract|inline)\b",
    re.IGNORECASE,
)
LASTS = lazy.compile(
    r"\b(?:always|never|from now on|going forward|from here on|in (?:the )?future|every(?:where)?"
    r"|convention|rule|policy|standard(?:i[sz]e)?"
    r"|by default|default|only|until|till|instead of|rather than|over \w+|for good|permanently"
    r"|whole|across|stay|stick|keep \w+ing|prefer|settle|as (?:a|our|the) \w+|for the rest of"
    r"|no longer|stop \w+ing|avoid|ban|must|off[- ]limits|project-?wide|team-?wide|repo-?wide"
    r"|in (?:this|the|our) (?:repo(?:sitory)?|project|code ?base)|from today|from now"
    r"|remember|note (?:this|that)|write (?:this|that|it) down)\b",
    re.IGNORECASE,
)
ONE_JOB = lazy.compile(
    r"^(?:add|fix|write|create|implement|refactor|update|run|re-?run|show|explain|make|build|check"
    r"|find|look|rename|delete|remove|move|test|debug|review|change|set up|install|reinstall"
    r"|generate|give|list|print|try|retry|convert|replace|open|read|deploy|start|merge|push|commit"
    r"|send|reply|rebase|revert|undo|restart|clean|bump|proceed|continue|apply|post|publish|tag"
    r"|close|squash|split|copy|download|upload|kill|clear|drop|format|sort|extract|take|skip|swap"
    r"|translate|see|cherry-pick|upgrade|downgrade|truncate|reset|would you like to see"
    r"|(?:do you )?want to see)\b.*\?$",
    re.IGNORECASE,
)
THIS_TIME = lazy.compile(
    r"\b(?:now|this (?:time|run|once|one|file|build)|once|(?:one|1) more time|for now|again|first"
    r"|my last \w+|as well|too)\b",
    re.IGNORECASE,
)
BROAD = lazy.compile(r"\b(?:each|any|all|new \w+s|\w+s should)\b", re.IGNORECASE)
CHECKS = lazy.compile(r"\b(?:right|correct|yes|yeah)\?$", re.IGNORECASE)
CHOOSES = lazy.compile(
    r"\b(?:use|go with|switch(?:ing)? to|move to|moving to|adopt|suggest|recommend|propose|we"
    r"|let'?s|leave|treat|keep)\b",
    re.IGNORECASE,
)
POINTS = lazy.compile(
    r"\b(?:that|this|it|there|them|those|these|so|such|same|then|ok|okay|good|agreed?|fine|deal"
    r"|sound|proceed|either|both)\b",
    re.IGNORECASE,
)
LEADS = lazy.compile(
    r"\b(?:suggest\w*|recommend\w*|propos\w+|i'?d|i would|we (?:should|could|can)|let'?s|use"
    r"|go with|rather|better|best)\b",
    re.IGNORECASE,
)
FACT = lazy.compile(
    r"^(?:is|are|was|were|does|did|has|have|had|which|where|who|when|what|why)\b", re.IGNORECASE
)
SHOWN = 260


def is_yes(prompt):
    spoken = said.sentences(prompt)
    if not spoken:
        return bool(MARKS.search(said.own_words(prompt)))
    first = MARKS.sub(" yes ", spoken[0]).strip().replace("\u2019", "'")
    if first.endswith("?"):
        return False
    head = re.split(r"[,;:.!\u2013\u2014]|\s-\s|\band\b", first, maxsplit=1)[0]
    closing = LAST_WORD.search(first)
    if closing and not REFUSES.search(first[: closing.start()]):
        return True
    for part in (first, head):
        if REFUSES.search(part) and not re.match(r"why not\b", part, re.IGNORECASE):
            continue
        rest = [word for word in re.findall(r"[\w']+", part.casefold()) if word not in YES_WORDS]
        left = [word for word in rest if word not in words.STOP]
        if OPENING.match(part) and len(left) <= SPARE:
            after = first[len(part) :] if part is head else ""
            return not re.match(r"[\W_]*(?:but|except|no|not|wait|only if)\b", after, re.IGNORECASE)
    return False


def shorten(text):
    return text if len(text) <= SHOWN else f"{text[: SHOWN - 3].rstrip()}..."


def leading(found, at):
    for place in range(at - 1, max(at - 8, -1), -1):
        if LEADS.search(found[place]) or LASTS.search(found[place]):
            return place
    return at - 1


def proposal(text):
    found = said.sentences(text)
    if not found:
        return ""
    asked = [at for at, part in enumerate(found) if part.endswith("?")]
    at = asked[-1] if asked and asked[-1] >= len(found) - 3 else len(found) - 1
    chosen = [found[at]]
    content = words.stems(found[at])
    while (
        at
        and len(chosen) < 3
        and (len(content) < 3 or (len(chosen) == 1 and POINTS.search(found[at])))
    ):
        at -= 1
        chosen.insert(0, found[at])
        content |= words.stems(found[at])
    joined = " ".join(chosen)
    return joined if len(joined) <= SHOWN else shorten(" ".join(chosen[-2:]))


def lasting(text):
    parts = said.sentences(text)
    if CHECKS.search(text) and not CHOOSES.search(text):
        return False
    if any(LASTS.search(part) for part in parts):
        return True
    last = parts[-1] if parts else ""
    if (
        SINGLE.search(text)
        or ONE_JOB.match(last)
        or (last.endswith("?") and THIS_TIME.search(last))
    ):
        return False
    if any(BROAD.search(part) or detect.strength(part.rstrip("?")) for part in parts):
        return True
    if CHOOSES.search(text):
        return None
    return None if last.endswith("?") and not FACT.search(last) else False


def agreed(call, prompt):
    if not is_yes(prompt):
        return "", False
    found = proposal(said.answered(call))
    kind = lasting(found) if found else False
    if kind is False or call.gate.known(found):
        return "", False
    return call.gate.fence(found), bool(kind)
