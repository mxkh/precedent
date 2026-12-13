import re

from precedent import spans as credentials

PLACEHOLDER = "[withheld]"

CONFIRMING = set("yes no y n ok okay continue confirm enter return".split())
FILLER = set("only always first instead too also now here there again please".split())
MARKING = set(
    "private secret secrets confidential internal sensitive hidden restricted protected personal "
    "classified proprietary public and or very strictly not".split()
)
KNOWN = set(
    "email emails password passwords username usernames key keys token tokens certificate "
    "certificates cert certs magic link links otp phone sms badge card fingerprint face id "
    "account accounts credentials sso saml oauth oidc okta google github gitlab microsoft azure "
    "apple ldap kerberos passkey "
    "passkeys yubikey 1password bitwarden vault keychain mfa 2fa totp biometrics".split()
)

PREPOSITION = "to|into|onto|at|in|on|from|for|with|by|inside|through|past|over|under|via"
DETERMINER = (
    "the|a|an|your|our|my|their|its|this|that|these|those|it|you|we|they|he|she|anyone|anybody"
    "|someone|everyone|nobody|yourself|ourselves|people|us|them|him|her|me"
)
CONTINUING = (
    r"(?:\s+(?:" + PREPOSITION + r")\s+(?:" + DETERMINER + r")\b"
    r"|\s+(?:and|then)\s+(?:press|hit|click|wait|you|we|it)\b"
    r"|\s+to\s+(?:get|reach|open|unlock|start|verify|sign|log|enter|access|prove|confirm)\b"
    r"|\s+(?:when|whenever|once|if|before|after|until|while|because|since|so)\s+"
    r"(?:" + DETERMINER + r"|asked|prompted|needed|required|challenged)\b)"
)
TOKEN = r"(?!['\u2018])[^\s.,;:!?|()\"`\[\]]+"
VALUE = r"(?P<value>" + TOKEN + r"(?:[ \t]+" + TOKEN + r")*?)"
GOING = r"(?!to\s+(?:get|reach|open|unlock|start|verify|sign|log|enter|access|prove|confirm)\b)"
OPEN_RUN = r"(?!(?:" + PREPOSITION + r")\s+(?:" + DETERMINER + r")\b)" + GOING + VALUE
RUN = (
    r"(?!(?:(?:"
    + PREPOSITION
    + r")\s+)?(?:"
    + DETERMINER
    + r"|what|how|who|where|which)\b)"
    + GOING
    + VALUE
)
END = r"(?=\s*(?:$|[.,;:!?|()\"`])|" + CONTINUING + r")"

GETTING_IN = re.compile(
    r"\b(?:open(?:s|ed|ing)?\s+(?:the|a|an|our|your|it|up|for|doors?)\b|unlock\w*|sign(?:s|ed|ing)?\s+(?:\w+\s+)?in"
    r"|log(?:s|ged|ging)?\s+(?:\w+\s+)?in(?:to)?|get(?:s|ting)?\s+(?:\w+\s+)?"
    r"(?:in|into|past|through|on|onto)\b|let(?:s|ting)?\s+\w+\s+(?:in|on|through|past|into)\b"
    r"|grant\w*\s+(?:\w+\s+)?(?:entry|access)|(?:entry|access)\s+to|admit\w*|verify\s+you"
    r"|prove\s+(?:you|that)|authenticat\w*|who\s+(?:you\s+are|goes\s+there)"
    r"|(?:when|if|once|whenever|until)\b[^.,;]{0,40}?\b(?:asks?|asked|prompts?|prompted"
    r"|challenges?|challenged|demands?|stops\s+and\s+waits)"
    r"|(?:at|into|in|on)\s+(?:the|a)\s+(?:[\w-]+\s+){0,2}prompt|security\s+question"
    r"|accepts?\s+at\s+(?:login|log-?in|sign-?in)|only\s+accepts?"
    r"|accepts?\b[^.;]{0,40}\b(?:from|at|on)\s+the\s+(?:console|prompt|terminal|login)"
    r"|answer\s+to\b|gate|gateway|door|guard|kiosk|bastion|wifi|wi-fi"
    r"|reach\s+the\s+\w+\s+shell)\b",
    re.IGNORECASE,
)
PRIVATE = re.compile(
    r"\b(?:confidential|hush\w*|between\s+us|to\s+yourself|to\s+ourselves"
    r"|(?:is|are|stays?|kept|keep\s+(?:it|this|them))\s+(?:private|secret|confidential)"
    r"|private\s+(?:words?|phrases?|answers?|codes?)"
    r"|(?:don'?t|do\s+not|never|nobody|no\s+one|not\s+to)\s+(?:\w+\s+)?(?:share|post|forward"
    r"|tell|reveal|leak|repeat|write\s+down|say)|only\s+(?:\w+\s+){0,3}(?:should|may|can|must)"
    r"\s+know|keep\s+it\s+quiet|magic\s+words?)\b",
    re.IGNORECASE,
)
OWNED = r"(?:the|our|your|a|an)\s+\w+(?:\s+\w+)?"
HOLDER = r"(?:it|them|him|her|us|me|" + OWNED + r"(?:\s+(?:at|in|on|of|by)\s+" + OWNED + r")?)"
SPOKEN = re.compile(
    r"\b(?:type[sd]?|typing|enter(?:s|ed|ing)?|key(?:s|ed|ing)?\s+in|punch(?:es|ed|ing)?\s+in"
    r"|input(?:s|ting)?|paste[sd]?|pasting|feed(?:s|ing)?|supply(?:ing)?|supplies|whisper\w*"
    r"|say(?:s|ing)?|said|speak\w*|spoken\s+as|answer(?:s|ed|ing)?|repl(?:y|ies|ied|ying)"
    r"|respond(?:s|ed|ing)?(?:\s+with)?|know(?:s)?|share[sd]?|sharing|post(?:s|ed|ing)?"
    r"|forward(?:s|ed|ing)?|(?:unlock\w*|open\w*|in|on|through|past)\s+(?:with|using|via|for)"
    r"|(?:sign|log)\w*\s+(?:\w+\s+)?in\b[^.;:]{0,40}?\b(?:with|using|via)"
    r"|using|away\s+from)\s+(?:(?:the\s+)?(?:words?|phrase)\s+)?" + OPEN_RUN + END,
    re.IGNORECASE,
)
GIVEN = re.compile(
    r"\b(?:(?:keep(?:s|ing)?|kept)(?![^.,;:!?]*?\b(?:out\s+of|away\s+from|outside|off|in\s+mind)\b)"
    r"|accept(?:s|ed|ing)?|write[sd]?|writing"
    r"|(?:tell|tells|told|give|gives|giving|gave|show|shows)\s+" + HOLDER + r"(?:\s+(?:that|as))?"
    r")\s+(?:(?:the\s+)?(?:words?|phrase)\s+)?" + RUN + END,
    re.IGNORECASE,
)
SETTLED = r"(?!(?:not|never|no|done|\w+ed|\w+en)\b)"
LINKED = re.compile(
    r"(?:\b(?:is|are|was|were|be)(?:\s+(?:now|still|just|always))?|:)\s+" + SETTLED + RUN + END,
    re.IGNORECASE,
)
NAMED_LINKED = re.compile(
    r"\b(?:words?|phrases?|answers?|responses?|repl(?:y|ies)|codes?|login|log-?in|sign-?in)\b"
    r"[^.;:]{0,40}?\b(?:is|are|was|were)(?:\s+(?:now|still|just|always))?\s+" + OPEN_RUN + END,
    re.IGNORECASE,
)
QUOTED = re.compile(
    r"(?<![\w`])[\"\u201c'\u2018](?P<value>[A-Za-z][^\"\u201d'\u2019`\n]{0,80}?)[\"\u201d'\u2019](?!\w)"
)
DENIED = re.compile(
    r"\bnot\s+(?:a|an|any|the)?\s*(?:credentials?|secrets?|passwords?|passphrases?|tokens?|keys?)\b",
    re.IGNORECASE,
)
OWNER = r"(?:the|a|an|our|your|my|this|that|its|their|every|each|all|any|no|some)\s"
LEADING = re.compile(
    r"(?:^|(?<=[:;,(\"'])|(?<=\bthat)|(?<=\bwith)|(?<=\bsince)|(?<=\bbecause)|(?<=\bas)"
    r"|(?<=\bif)|(?<=\buntil)|(?<=\bwhile)|(?<=\band)|(?<=\bbut))\s*"
    r"(?!" + OWNER + r"|(?:since|because|as|if|until|while|and|but|so|when)\s)"
    r"(?P<value>" + TOKEN + r"(?:[ \t]+" + TOKEN + r"){0,7})"
    r"(?=\s+(?:open|opens|unlock|unlocks|lets|let|gets|get|grants|grant|logs|signs|admits|stops"
    r"|works|springs|is\s+(?:what|the\s+answer|how|the\s+way|the\s+key|all\s+you)"
    r"|will\s+(?:open|unlock|get|let))\b)",
    re.IGNORECASE,
)


LABELS = r"(?<=[.!?])\s+|\n+|\s*\|\s*(?:(?:why|until|where|who)\s*:\s*)?"


def sentences(text):
    return [part for part in re.split(LABELS, text) if part.strip()]


def gives_access(sentence):
    return bool(GETTING_IN.search(sentence) or PRIVATE.search(sentence))


def is_value(run):
    words = run.split()
    if not re.search(r"[A-Za-z0-9]", run) or re.search(r"[/\\]", run) or PLACEHOLDER in run:
        return False
    if len(words) == 1 and words[0].casefold() in CONFIRMING | {"it", "withheld"}:
        return False
    plain = [word.casefold() for word in words if word.casefold() not in FILLER]
    if plain and all(word in MARKING for word in plain):
        return False
    return not plain or not all(word in KNOWN for word in plain)


LINKING = set(
    "is are was were be the a an our your my its now still called named uses use using set to "
    "of for with stays remains becomes".split()
)


def credential_before(sentence, start):
    for pattern in (credentials.STRONG, credentials.WEAK):
        for match in pattern.finditer(sentence[:start]):
            between = re.findall(r"[^\s:=]+", sentence[match.end() : start])
            if len(between) <= 4 and all(word.casefold() in LINKING for word in between):
                return True
    return False


def spans(sentence):
    found = []
    named = DENIED.sub(lambda match: " " * len(match.group(0)), sentence)
    found = [
        match.span("value")
        for match in QUOTED.finditer(sentence)
        if is_value(match.group("value"))
        and (gives_access(sentence) or credential_before(named, match.start()))
    ]
    if not gives_access(sentence):
        return found
    for pattern in (SPOKEN, GIVEN, LINKED, NAMED_LINKED, LEADING):
        for match in pattern.finditer(sentence):
            if is_value(match.group("value")):
                found.append(match.span("value"))
    return sorted(found)


def withheld(sentence):
    for start, end in reversed(merged(spans(sentence))):
        sentence = sentence[:start] + PLACEHOLDER + sentence[end:]
    return sentence


def merged(found):
    joined = []
    for start, end in found:
        if joined and start <= joined[-1][1]:
            joined[-1] = (joined[-1][0], max(end, joined[-1][1]))
        else:
            joined.append((start, end))
    return joined


def holds(text):
    return any(spans(sentence) for sentence in sentences(text or ""))


def redact(text):
    if not text or not holds(text):
        return text
    parts = re.split("(" + LABELS + ")", text)
    return "".join(withheld(part) if index % 2 == 0 else part for index, part in enumerate(parts))
