import re

from precedent import lazy
from precedent import spans as credentials
from precedent.vocabulary import rule_words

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
    "passkeys yubikey 1password bitwarden vault keychain mfa 2fa totp biometrics jwt jwts bearer "
    "basic hmac rsa ed25519 ecdsa pat pats api".split()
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
    r"(?:(?=(?-i:[A-Z0-9]{2,})\b)|(?!(?:(?:"
    + PREPOSITION
    + r")\s+)?(?:"
    + DETERMINER
    + r"|what|how|who|where|which)\b))"
    + GOING
    + VALUE
)
END = r"(?=\s*(?:$|[.,;:!?|()\"`])|" + CONTINUING + r")"

GETTING_IN = lazy.compile(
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
    r"|(?:safe|locker|padlock|cabinet|lock|laptop|phone|tablet)\b[^.;]{0,40}\b(?:open|unlock)s?"
    r"|(?:decrypt|unzip|unpack|extract)\w*|encrypted\b[^.;]{0,30}\bopen\s+(?:it|them)"
    r"|answer\s+to\b|gate|door|kiosk|(?:works?|working)\s+on\s+the\s+gateway|bastion|wifi|wi-fi"
    r"|reach\s+the\s+\w+\s+shell)\b",
    re.IGNORECASE,
)
PRIVATE = lazy.compile(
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
SPOKEN = lazy.compile(
    r"\b(?:type[sd]?|typing|enter(?:s|ed|ing)?|key(?:s|ed|ing)?\s+in|punch(?:es|ed|ing)?\s+in"
    r"|input(?:s|ting)?|paste[sd]?|pasting|feed(?:s|ing)?|supply(?:ing)?|supplies|whisper\w*"
    r"|say(?:s|ing)?|said|speak\w*|spoken\s+as|answer(?:s|ed|ing)?|repl(?:y|ies|ied|ying)"
    r"|respond(?:s|ed|ing)?(?:\s+with)?|know(?:s)?|share[sd]?|sharing|post(?:s|ed|ing)?"
    r"|forward(?:s|ed|ing)?|(?:unlock\w*|open\w*|in|on|through|past)\s+(?:with|using|via|for)"
    r"|(?:unlock|open|decrypt|extract|unzip|unpack)\w*\s+(?:it|them|this|that|(?:the|our)\s+\w+)"
    r"\s+(?:with|using|via)"
    r"|(?:sign|log)\w*\s+(?:\w+\s+)?in\b[^.;:]{0,40}?\b(?:with|using|via)"
    r"|using|away\s+from)\s+(?:(?:the\s+)?(?:words?|phrase)\s+)?" + OPEN_RUN + END,
    re.IGNORECASE,
)
GIVEN = lazy.compile(
    r"\b(?:(?:keep(?:s|ing)?|kept)(?![^.,;:!?]*?\b(?-i:out\s+of|away\s+from|outside|off|in\s+mind)\b)"
    r"|accept(?:s|ed|ing)?|write[sd]?|writing"
    r"|(?:tell|tells|told|give|gives|giving|gave|show|shows)\s+" + HOLDER + r"(?:\s+(?:that|as))?"
    r")\s+(?:(?:the\s+)?(?:words?|phrase)\s+)?" + RUN + END,
    re.IGNORECASE,
)
SETTLED = r"(?!(?:not|never|no|done|\w+ed|\w+en)\b)"
LINKED = lazy.compile(
    r"(?:\b(?:is|are|was|were|be)(?:\s+(?:now|still|just|always))?|:)\s+" + SETTLED + RUN + END,
    re.IGNORECASE,
)
NAMED_LINKED = lazy.compile(
    r"\b(?:words?|phrases?|answers?|responses?|repl(?:y|ies)|codes?|login|log-?in|sign-?in)\b"
    r"[^.;:]{0,40}?\b(?:is|are|was|were)(?:\s+(?:now|still|just|always))?\s+" + OPEN_RUN + END,
    re.IGNORECASE,
)
QUOTED = lazy.compile(
    r"(?<![\w`])[\"\u201c'\u2018](?P<value>[A-Za-z][^\"\u201d'\u2019`\n]{0,80}?)[\"\u201d'\u2019](?!\w)"
)
DENIED = lazy.compile(
    r"\bnot\s+(?:a|an|any|the)?\s*(?:credentials?|secrets?|passwords?|passphrases?|tokens?|keys?)\b",
    re.IGNORECASE,
)
OWNER = r"(?:the|a|an|our|your|my|this|that|its|their|every|each|all|any|no|some)\s"
LEADING = lazy.compile(
    r"(?:^|(?<=[:;,(\"'])|(?<=\bthat)|(?<=\bwith)|(?<=\bsince)|(?<=\bbecause)|(?<=\bas)"
    r"|(?<=\bif)|(?<=\buntil)|(?<=\bwhile)|(?<=\band)|(?<=\bbut))\s*"
    r"(?!" + OWNER + r"(?!is\s)|(?:since|because|as|if|until|while|and|but|so|when)\s)"
    r"(?P<value>" + TOKEN + r"(?:[ \t]+" + TOKEN + r"){0,7})"
    r"(?=\s+(?:open|opens|unlock|unlocks|lets|let|gets|get|grants|grant|logs|signs|admits|stops"
    r"|works|springs|is\s+(?:what|the\s+answer|how|the\s+way|the\s+key|all\s+you)"
    r"|will\s+(?:open|unlock|get|let))\b)",
    re.IGNORECASE,
)


CREDENTIAL = (
    r"(?:pass(?:words?|wds?|wrds?|phrases?|codes?|keys?)|pw(?:ds?|s)?|pswds?|creds?"
    r"|credentials?|secrets?|tokens?|toks?|tkns?|api[\s_-]?keys?|access[\s_-]?keys?|keycodes?"
    r"|(?:door|gate|kiosk|alarm|lock|locker|safe|entry|access|wifi|wi-fi|pin|unlock|login"
    r"|sign-?in|otp|mfa|2fa|security)\s+codes?|logins?|log-?ins?|sign-?ins?|logons?"
    r"|auth(?:\s+(?:strings?|tokens?|keys?|codes?|headers?|values?))?|otps?|(?-i:PINs?)"
    r"|pins?\s+(?:codes?|numbers?)|(?:the|our|my|your|admin|root|user|wifi|vpn|db|ssh|its|their"
    r"|shared|demo)\s+pass|pass(?=\s+for\s))"
)
POINTING = (
    r"(?!(?:in|inside|from|under|via|at|on|behind)\s+(?:the|a|an|our|your|their|its|my)\b)"
    r"(?!(?:see|check|ask|look\s+(?:in|at|up)|read|get|fetch|pull|find)\s+(?:the|our|your|their|it|in|at|from|under)\b)"
    r"(?!(?:comes?|lives?|sits?|is\s+kept)\s+(?:in|from|under|at)\b)"
    r"(?![A-Z][A-Z0-9]*_[A-Z0-9_]+\b)(?!\$)"
)
DESCRIBING = set(
    "kept managed set read loaded provided available stored held saved injected rotated required "
    "optional needed missing empty unset blank different secret private handled done hashed "
    "encrypted salted generated expired revoked changed reset updated configured defined "
    "documented mounted fetched pulled synced scoped masked redacted hidden protected locked "
    "disabled enabled valid invalid wrong weak strong long short broken given written taken known "
    "unknown used unused ignored checked validated verified logged printed committed leaked "
    "compromised out correct sensitive temporary per only every each monthly weekly daily hourly "
    "yearly nightly quarterly by in on at from with via and or a an the our your their its this "
    "that elsewhere somewhere there here separately automatically manually case none same not "
    "never no variable variables env environment item items entry entries path paths manager "
    "store vault vaults file files field fields folder secrets service services ssm parameter "
    "parameters setting settings config configuration actions ci pipeline runner runners keyring "
    "keychain team shared under named called".split()
)
QUALIFIER = (
    r"(?:\s+(?:for|on|of|to|at)\s+(?:(?:the|our|a|an|your|my)\s+)?[\w.-]+(?:\s+[\w.-]+){0,2}?)?"
)
LINKER = (
    r"\s*(?:[:=]|\b(?:is|are|was|were)(?:\s+(?:now|still|just|always|currently))?"
    r"|\bset\s+to)\s*"
)
NAMED_CREDENTIAL = lazy.compile(
    r"\b"
    + CREDENTIAL
    + QUALIFIER
    + LINKER
    + POINTING
    + r"(?:(?P<user>[\w.@-]+)\s*(?:/|,)\s*(?=\S))?"
    + POINTING
    + r"(?P<value>"
    + TOKEN
    + r"(?:[ \t]+"
    + TOKEN
    + r")*?)"
    + END,
    re.IGNORECASE,
)
USED_CREDENTIAL = lazy.compile(
    r"\b(?:use|using|with|enter|type|try)\s+(?:the\s+)?"
    r"(?:pass(?:words?|wds?|phrases?|codes?)?|pw(?:ds?|s)?|pswds?|creds?|toks?|tkns?|(?-i:PINs?))\s+"
    + POINTING
    + r"(?P<value>"
    + TOKEN
    + r"(?:[ \t]+"
    + TOKEN
    + r")*?)"
    + END,
    re.IGNORECASE,
)
ACCOUNT_PAIR = lazy.compile(
    r"\b(?:as\s+[\w.@-]+|root|admin|administrator|deploy|deployer|ops|viewer|guest|user|test"
    r"|demo|ubuntu|postgres|sa|service|bot)\s+/\s+"
    + POINTING
    + r"(?P<value>"
    + TOKEN
    + r"(?:[ \t]+"
    + TOKEN
    + r")*?)"
    + END,
    re.IGNORECASE,
)
LITERAL = lazy.compile(
    r"`(?P<code>[^`\n]{1,80})`|(?<![\w`])[\"\u201c'\u2018](?P<quoted>[^\"\u201d'\u2019`\n]{1,80}?)"
    r"[\"\u201d'\u2019](?!\w)"
)
ACCESS_WORD = lazy.compile(
    r"\b(?:" + CREDENTIAL + r"|log\s*in|sign\s*in|ssh|unlock\w*|admin|account|vpn|wifi"
    r"|wi-fi|door|gate|kiosk)\b",
    re.IGNORECASE,
)
COMMAND = lazy.compile(
    r"^(?:git|gh|make|npm|npx|yarn|pnpm|docker|kubectl|aws|gcloud|az|ssh|scp|curl|python3?|pip"
    r"|poetry|uv|go|cargo|terraform|helm|vault|op|bw|bash|sh|sudo)\s"
)
NOT_SECRET = lazy.compile(
    r"^(?:[A-Z][A-Z0-9]*_[A-Z0-9_]+|\$\w+|[\w.-]*/[\w./-]*|[\w-]+\.\w{1,5}|-\S+.*"
    r"|(?:\S+\s+)+--?\S+.*)$"
)


IDENTIFIER_PART = lazy.compile(r"(?i:token|key|secret|auth|pass|password|login|cred|credential)s?")


def is_identifier(text):
    pieces = re.findall(r"[A-Z]?[a-z]+|[A-Z]+(?![a-z])|\d+", text)
    single = re.fullmatch(r"[A-Za-z][\w]*", text) and len(pieces) >= 2
    return bool(single) and any(IDENTIFIER_PART.fullmatch(piece) for piece in pieces)


REACH = 200


def blank(match):
    return " " * len(match.group(0))


def literal_near_access(sentence, match):
    inside = match.group("code") or match.group("quoted") or ""
    if is_identifier(inside.strip()):
        return False
    if not is_value(inside) and not re.search(r"\d", inside):
        return False
    left = LITERAL.sub(blank, sentence[max(match.start() - REACH, 0) : match.start()])
    right = LITERAL.sub(blank, sentence[match.end() : match.end() + REACH])
    before = re.findall(r"\S+", left)[-6:]
    after = re.findall(r"\S+", right)[:6]
    linked = re.search(r"(?::|=|\b(?:is|are|was|were|to))\s*$", left[-40:])
    used_as = re.match(rf"\s*as\s+(?:[\w-]+\s+){{0,3}}?{CREDENTIAL}\b", right, re.IGNORECASE)
    if NOT_SECRET.match(inside.strip()):
        return False
    if COMMAND.match(inside.strip()) and not (
        used_as or (linked and re.search(rf"\b{CREDENTIAL}\b", " ".join(before), re.IGNORECASE))
    ):
        return False
    return bool(ACCESS_WORD.search(" ".join(before)) or ACCESS_WORD.search(" ".join(after)))


LINKS = set(
    "every each by in on with via at from to into as monthly weekly daily hourly yearly nightly "
    "once per automatically manually separately through before after when for".split()
)


LOCATED = lazy.compile(r"\b(?:under|item|entry|folder|vault|path)\s+(?:the\s+)?$", re.IGNORECASE)


KEPT_AT = lazy.compile(
    r"\b(?:1password|bitwarden|lastpass|keepass\w*|dashlane|keychain"
    r"|vault(?!\s+(?:pass|phrase|key|word|pin|code|unseal|secret\s+is))|secrets?\s+manager"
    r"|key\s+vault|parameter\s+store|ssm|doppler|infisical|env(?:ironment)?\s+var(?:iable)?s?"
    r"|github\s+secrets|\.env)\b",
    re.IGNORECASE,
)
POINTS_AT = lazy.compile(
    r"(?:(?:kept|stored|held|saved|only)\s+){0,2}(?:in|at|under|from|inside)\s", re.IGNORECASE
)


def is_participle(word):
    if not re.fullmatch(r"[a-z]+(?:ed|en)", word):
        return False
    roots = {word, word[:-1], word[:-2], word[:-3], f"{word[:-3]}y"}
    return bool(roots & rule_words())


def describes(run):
    if POINTS_AT.match(run) and KEPT_AT.search(run):
        return True
    words = re.findall(r"\$?[\w-]+", run)
    if len(words) == 1 and is_participle(words[0].casefold()):
        return True
    if len(words) > 1 and words[1].casefold() in LINKS:
        first = words[0].casefold()
        if first in DESCRIBING or is_participle(first):
            return True
    return bool(words) and all(described(word) for word in words)


def described(word):
    if re.fullmatch(r"[A-Z][A-Z0-9]*_[A-Z0-9_]+|\$\w+", word):
        return True
    plain = word.casefold().strip("-")
    return plain in DESCRIBING or plain.rstrip("0123456789") in KNOWN or plain in FILLER


LABELS = r"(?<=[.!?])\s+|\n+|\s*\|\s*(?:(?:why|until|where|who)\s*:\s*)?"


def sentences(text):
    return [part for part in re.split(LABELS, text) if part.strip()]


def gives_access(sentence):
    return bool(GETTING_IN.search(sentence) or PRIVATE.search(sentence))


def is_value(run):
    words = run.split()
    if not re.search(r"[A-Za-z0-9]", run) or re.search(r"\S/\S|\\", run) or PLACEHOLDER in run:
        return False
    if len(words) == 1 and words[0].casefold() in CONFIRMING | {"it", "withheld"}:
        return False
    plain = [word.casefold() for word in words if word.casefold() not in FILLER]
    if plain and all(word in MARKING for word in plain):
        return False
    return not plain or not all(word.rstrip("0123456789") in KNOWN for word in plain)


LINKING = set(
    "is are was were be the a an our your my its now still called named uses use using set to "
    "of for with stays remains becomes".split()
)


def credential_before(sentence, start):
    near = sentence[max(start - REACH, 0) : start]
    for pattern in (credentials.STRONG, credentials.WEAK):
        for match in pattern.finditer(near):
            between = re.findall(r"[^\s:=]+", near[match.end() :])
            if len(between) <= 4 and all(word.casefold() in LINKING for word in between):
                return True
    return False


USERS = [
    lazy.compile(
        r"\bas\s+(?P<user>[\w.@-]+?)\s*(?:/|:|,(?!\s*(?:because|since|so|and|but|not|as|to|which|or"
        r"|it|we|they|the|until|when|if|never|always|no|my|our|your|his|her|their|an?|this|that"
        r"|please|unless|instead|except|for|with|in|on|at|by|per|he|she|you|i)\b))\s*\S",
        re.IGNORECASE,
    ),
    lazy.compile(
        r"\b(?:account|user|login|creds?|credentials?)\s*(?:is|are|:)\s+(?P<user>[\w.@-]+?)\s*(?:/|,|:)\s*\S",
        re.IGNORECASE,
    ),
    lazy.compile(
        r"\b(?:user(?:name)?|usr|uid)[\"']?\s*[=:]\s*[\"']?(?P<user>[\w.@-]+)", re.IGNORECASE
    ),
    lazy.compile(r"(?<![\w/])(?P<user>[A-Za-z][\w.-]*):[^\s@/]+@\w"),
    lazy.compile(
        r"(?:^|(?:why|until|where|who)\s*:\s*)\W*(?P<user>[\w.-]+)\s+/\s+\S", re.IGNORECASE
    ),
]


def users(sentence):
    found = set()
    for pattern in USERS:
        for match in pattern.finditer(sentence):
            found.add((match.start("user"), match.end("user")))
    return found


def paired_users_hidden(sentence):
    for start, end in sorted(users(sentence), reverse=True):
        rest = re.match(r"\s*(?:/|,|:)\s*", sentence[end:])
        if rest and sentence[end + rest.end() :].startswith(PLACEHOLDER):
            sentence = (
                sentence[:start] + PLACEHOLDER + sentence[end + rest.end() + len(PLACEHOLDER) :]
            )
    return sentence


def past_user(sentence, span, names):
    start, end = span
    for user_start, user_end in names:
        if user_start == start:
            rest = re.match(r"\s*(?:/|,|:)\s*", sentence[user_end:])
            if rest and user_end + rest.end() < end:
                return (user_end + rest.end(), end)
    return span


def spans(sentence):
    found = []
    named = DENIED.sub(lambda match: " " * len(match.group(0)), sentence)
    found = [
        match.span("value")
        for match in QUOTED.finditer(sentence)
        if is_value(match.group("value"))
        and (gives_access(sentence) or credential_before(named, match.start()))
    ]
    for match in LITERAL.finditer(sentence):
        if literal_near_access(named, match):
            group = "code" if match.group("code") is not None else "quoted"
            found.append(match.span(group))
    for pattern in (NAMED_CREDENTIAL, USED_CREDENTIAL, ACCOUNT_PAIR):
        for match in pattern.finditer(named):
            run = match.group("value")
            if pattern is ACCOUNT_PAIR and LOCATED.search(named[: match.start()]):
                continue
            if is_value(run) and not describes(run):
                found.append(match.span("value"))
    if not gives_access(sentence):
        return sorted(found)
    for pattern in (SPOKEN, GIVEN, LINKED, NAMED_LINKED, LEADING):
        for match in pattern.finditer(sentence):
            if is_value(match.group("value")):
                found.append(match.span("value"))
    return sorted(found)


def without_users(sentence, found):
    names = users(sentence)
    return sorted(past_user(sentence, span, names) for span in found)


def withheld(sentence):
    for start, end in reversed(merged(without_users(sentence, spans(sentence)))):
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
