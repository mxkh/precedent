import re

from precedent import lazy, withhold
from precedent.vocabulary import rule_words

PLACEHOLDER = withhold.PLACEHOLDER

CREDENTIAL = (
    r"[\w-]*pass(?:words?|wds?|wrds?|phrases?|codes?)|pas+w?[ow]?r?ds?|passwrod|(?-i:PATs?)|p/w|pwds?|pws?|pswds?|creds?|credentials?"
    r"|(?:\w+[_-])?secrets?|otps?|(?-i:PINs?)|(?-i:\w+_(?:PASS|PW|PWD|KEY|TOKEN|AUTH))"
    r"|(?:the|a|my|your|our|its|their|card|sim|door|alarm|phone|tablet)\s+pins?"
    r"|(?:api|access|secret|private|signing|encryption|licen[cs]e|master|deploy|ssh|service|hmac"
    r"|personal|server|partner"
    r"|network|wifi|account|storage)[\s_-]?keys?|(?:api|access|bearer|refresh|bypass|auth|bot"
    r"|deploy|partner|service)[\s_-]?tokens?|(?:door|lock|gate|alarm|backup|security|access"
    r"|recovery|unlock|entry|safe|garage|one-time)[\s_-]?codes?|magic\s+words?"
    r"|superuser|(?:root|admin|service)\s+(?:user|account|login)"
    r"|(?:secret|security)\s+(?:question|answer)|connection\s+strings?"
    r"|(?:seed|recovery|backup|secret|unlock|vault)[\s_-]?(?:phrases?|words?)|mnemonics?|psks?"
    r"|(?:pre-?shared|shared|unseal|encryption|decryption|recovery|backup|session|webhook)[\s_-]?keys?"
)
FOREIGN = (
    r"passw(?:ort|örter|oerter)\w*|kennw(?:ort|örter)\w*|zugangs(?:daten|code)\w*|\w*schlüssel\w*"
    r"|\w*türcode\w*|contraseñas?|contrasenas?|claves?|credenciales|mots?\s+de\s+passe|mdp"
    r"|identifiants?|jetons?|clés?|senhas?|chaves?|palavra-passe|wachtwoord\w*|wachtwoordzin\w*|\w*sleutels?"
    r"|has[łl][oaem]\w*|klucz\w*|parola\w*|chiav[ei]|credenziali|segret[oi]|lösenord\w*|losenord\w*"
    r"|salasana\w*|hesl[oa]\w*|jelszó\w*|şifre\w*|sifre\w*|anahtar\w*|adgangskode\w*|passord\w*"
    r"|(?:[\w-]*-)?парол\w*|пасс?(?:\u0430|\u0443|\u043e\u043c)?|пасворд\w*|пассворд\w*"
    r"|ключ\w*|токен\w*|секрет\w*|пін-?код\w*|пин-?код\w*"
    r"|код\s+(?:від|от|до|к|для|доступу|доступа)\b|логін\w*|логин\w*|доступи|доступы"
    r"|密码|密碼|パスワード|비밀번호"
)
LOOSE = (
    r"keys?|tokens?|toks?|tkns?|logins?|log-?ins?|sign-?ins?|logons?|auth(?:entication)?|seeds?"
    r"|mfa|2fa|totps?|combo|combination|passkeys?"
    r"|(?:the|our|my|your|old|new|root|admin|db|wifi|wi-fi|vpn|shared|demo|test|staging|user)\s+pass"
    r"|(?<=,\s)pass|pass(?=\s*(?:[:=]|is\b|for\b))|(?:code|kod|código|codice)\b(?=.*\b(?:doors?|gates?"
    r"|alarms?|safe|office|garage|alarma?|datacenter)\b)|(?<=\balarm\s)code|code(?=\s+van\b)"
    r"|usr|username"
)
HARMLESS = lazy.compile(
    r"\b(?:primary|foreign|partition|sort|shard|cache|redis|composite|natural|surrogate|unique"
    r"|object|json|dict\w*|map|hash|query|react|i18n|translation|locale|localstorage|storage"
    r"|lookup|index|arrow|enter|escape|tab|shortcut|config|header|flag|state|row|list|routing"
    r"|idempotency|yaml|env|message)\s+keys?\b"
    r"|\b(?:design|spacing|colou?r|lexer|css|style|theme|llm|input|output|prompt|completion"
    r"|context|max|parser|syntax|cancellation|typography)\s+tokens?\b"
    r"|\btokens?\s+(?:budgets?|counts?|limits?|usage|types?|windows?|streams?|per)\b"
    r"|\b(?:\d+|count|fewer|more)\s+tokens?\b|\bkeys?\s+(?:order|names?|presses?|results?)\b",
    re.IGNORECASE,
)
STRICT = lazy.compile(rf"(?<![\w-])(?:{CREDENTIAL}|{FOREIGN})(?![\w])", re.IGNORECASE)
ACCESS = lazy.compile(rf"(?<![\w-])(?:{CREDENTIAL}|{FOREIGN}|{LOOSE})(?![\w])", re.IGNORECASE)
UNITS = (
    r"(?:ms|s|m|h|d|px|r?em|%|[kmg]b|days?|hours?|hrs?|minutes?|mins?|seconds?|secs?|weeks?|months?"
    r"|years?|characters?|chars?|bits?|bytes?|requests?|times|attempts?|tokens?|digits?|rounds?"
    r"|users?|people|retries|items?|per)"
)
GIVING = lazy.compile(
    r"(?:\s+(?:header|value|string|field|entry)){0,2}"
    r"[\"']?(?:\s+(?:for|on|of|to|at|in|here|there|van|von|vom|der|del|della|di|du|de|do|da)"
    r"(?:\s+[\w.-]+){0,4}?)?\s*(?:\b(?:is|are|was|were|be|stays?|remains?|equals|becomes?|to|now|with|its|it's)\b"
    r"|[:=?,/]|->|=>|[\u2192\u2013\u2014]|\s-\s)",
    re.IGNORECASE,
)
STRUCTURED = lazy.compile(
    r"[\"']?\b(?:user|username|login|pass\w*|pwd|secret|token|key|auth)\b[\"']?\s*[:=]\s*\S"
    r"|\w(?:Token|Pass(?:word)?|Secret|Auth|Key)[\"']?\s*[:=]\s*\S",
    re.IGNORECASE,
)
EMBEDDED = lazy.compile(
    r"(?<![\w/])[A-Za-z][\w.-]*:[^\s@/]+@\w|\s(?:-u|--user)[ =]?\S+:\S"
    r"|\b(?:(?:root|admin|administrator|sa)\s?/\s?"
    r"|(?:deploy|deployer|ops|viewer|guest|ubuntu|postgres|bot)\s+/\s+)\S+(?:\s+\S+){0,4}"
    r"\s+(?:gets?|opens?|works?|logs?|on|for|at|in|will)\b",
)
KEPT_AT = withhold.KEPT_AT
GIVES = lazy.compile(
    r"\b(?:is|are|was|=)\s+(?!(?:in|at|under|kept|stored|held|from|inside|read|loaded|the\s+one\s+in)"
    r"\b)\S|:\s*(?!(?:see|read|check|look|ask|in|from|under|stored|kept)\b)\S",
    re.IGNORECASE,
)
FOREIGN_SMALL = lazy.compile(
    r"(?<!\w)(?:el|la|los|las|es|del|una|der|das|dem|ist|und|f\u00fcr|le|les|du|est|et|pour|il|lo"
    r"|\u00e8|che|di|\u00e9|uma|para|het|een|van|voor|jest|nie|ve|bir|\u0438|\u0456"
    r"|\u043d\u0430|\u0434\u043b\u044f|\u0432|\u0443|\u0434\u043e)(?!\w)",
    re.IGNORECASE,
)
FAR_LETTER = lazy.compile(r"[^\W\d_a-zA-Z]")
PLACE_ENDS = lazy.compile(
    r"[;:?!\u2013\u2014]|\.(?=\s|$)|\b(?:is|are|was|and|but|with)\b"
    r"|,(?!\s*(?:the\s+)?(?:items?|entry|entries|under|in|at|path|folder|vault|section|group)\b)",
    re.IGNORECASE,
)
ENV_NAME = lazy.compile(r"\$?\{?[A-Z][A-Z0-9]*(?:_[A-Z0-9]+)+\}?")
FILE = lazy.compile(
    r"(?:\.{0,2}/)?(?:[\w@.-]+/)*[\w@-][\w.@-]*\.(?:json|ya?ml|toml|py|[jt]sx?|rb|go|php|md|ini|cfg"
    r"|conf|env|sh|sql|css|scss|html|xml|java|kt|rs|cs|vue|lock|txt)"
    r"|(?:[\w@.*-]+/){2,}[\w@.*-]*|(?:src|tests?|docs|app|apps|lib|config|infra|packages)/[\w./*-]+"
)
AMOUNT = lazy.compile(rf"\d[\d.,]*(?:\s?{UNITS})(?![\w])", re.IGNORECASE)
STATUS = r"(?:returns?|status|http|error|errors|codes?|or|and)"
SIGNED = lazy.compile(
    rf"\bAgreed (?:by [^.]+ )?on \d{{4}}-\d\d-\d\d\.?|\b\d{{4}}-\d\d-\d\d\b"
    rf"|(?<=\b)(?:{STATUS})\s+[1-5]\d\d\b(?!\d)",
    re.IGNORECASE,
)
ODD = lazy.compile(r"\w[!#$%&*^~+]+\w")
SENTENCE = lazy.compile(
    r"((?<=[.!?])[\"')]*\s+|\n+|\s*\|\s*(?:(?:why|until|where|who)\s*:\s*)?)", re.I
)
CONTINUES = lazy.compile(
    r"\s*(?:it|its|it's|that|that's|this|now|new|the\s+(?:new|old)|use|type|enter)\b", re.IGNORECASE
)
POINTS_BACK = lazy.compile(r"\s*(?:that|this|it|is|which)\b", re.IGNORECASE)
LINKED = lazy.compile(
    r"(?:\b(?:is|are|was|were|stays?|stay|be|to|now|its|it's|with)\b|[:=]|->|=>|[\u2192\u2013\u2014])\s*"
    r"(?P<tail>[^.,;:!?()|\n]+)",
    re.IGNORECASE,
)

DETERMINERS = "the|a|an|our|your|my|its|now|still|just|always|currently|set\\s+to"
STATED = lazy.compile(
    r"(?:\s+(?:header|value|string|field|entry)){0,2}"
    r"[\"']?(?:\s+(?:for|on|of|to|at|here|there)(?:\s+[\w.-]+){0,4}?)?"
    r"(?:\s+(?:lautet|hei(?:ss|\u00df)t|ist|es|est|jest|to|\u00e8|\u00e9|\u0446\u0435|\u044d\u0442\u043e))?\s*"
    r"(?:\b(?:(?:was|is|has\s+been|got)\s+)?(?:changed|set|reset|updated|switched)\s+to\b"
    r"|\b(?:is|are|was|were)\b|:=|[:=]|->|=>|[\u2192\u2013\u2014]|\s-\s|\(|\bto\b)\s*"
    r"(?P<tail>[^.,;!?()|\n]+)",
    re.IGNORECASE,
)


RUN = r"(?P<value>(?!\[)[^\s,;()|]+(?:[ \t]+[^\s,;()|]+){0,5}?)"
STOPS = (
    r"(?=\s*(?:$|[,;()|]|[.!?:](?:\s|$))|\s+(?:when|whenever|if|once|to|for|on|in|at|and|or|there|here"
    r"|because|since|until|before|after|as|while|so|but|it|its|that|this|which|is|never|same|then)\b)"
)
ENTERING = (
    r"(?:type|enter|paste|use|put|send|supply|give(?:\s+it)?|answer(?:\s+with)?|say|try"
    r"|dial|press|pass|uses|entering|typing)"
)
PROMPT = (
    r"(?:\basks?\b|\basking\b|\bprompt\w*|\bwants\b|\b(?:log-?in|sign-?in|lock)\s+screen|\bunseal\w*"
    r"|\bdecrypt\w*|\bunlock\w*|\blog-?\s?in\b|\bsign\s+in\b|\bauth(?:entication)? failed"
    r"|\bcryptsetup\b|\bbuzz(?:es|er)\b|\bintercom\b|\baccount\b)"
)
SYSTEM = (
    r"(?:sudo|admin|router|vault|console|safe|door|lock|alarm|panel|user|login|account|database|db"
    r"|postgres|mysql|redis|vpn|wi-?fi|laptop|phone|tablet)"
)
HANDED = [
    lazy.compile(pattern, re.IGNORECASE)
    for pattern in (
        rf"\b(?:has|have|uses?|used|using|with|sets?|takes?|wants?|enter|type|gives?|put)\s+{RUN}"
        rf"\s+as\s+(?:(?:the|its|a|an|our|my|your)\s+)?(?:\w+\s+)?(?:{CREDENTIAL}|{LOOSE})\b",
        rf"\b(?:encrypted|decrypted|locked|unlocked|protected|sealed|secured|guarded)\s+(?:with|by|using)"
        rf"\s+{RUN}{STOPS}",
        rf"\b(?:encrypt|decrypt|unlock|unseal|open|unzip|extract)\s+(?:it|them|that|(?:the|our)\s+\w+)"
        rf"\s+(?:with|using)\s+{RUN}{STOPS}",
        rf"{PROMPT}[^.;|]*?\b{ENTERING}\s+(?:\S+\s+(?:and\s+)?then\s+)?{RUN}{STOPS}",
        rf"{PROMPT}[^.;|]*?\b{ENTERING}\s+\S+\s+(?:and\s+)?then\s+{RUN}{STOPS}",
        rf"\b{ENTERING}\s+{RUN}{STOPS}[^.;|]*?{PROMPT}",
        rf"\b(?:bearer|basic|authorization:(?:\s*\w+)?)\s+{RUN}(?=[`\"'])",
        r"\b(?:bearer|basic)\s+(?P<value>(?=\S*\d)[^\s,;`\"']+)",
        rf"\b(?:account|user|login|creds?|credentials)\s*(?:is|are|:)\s+[\w.@-]+,\s+{RUN}{STOPS}",
        rf"\bauth\w*\s+(?:header|string|token|value)(?:\s+value)?\s*(?:is|=|:)\s+{RUN}{STOPS}",
        rf"\s--(?:pass\w*|token|secret|api-?key)[ =]{RUN}{STOPS}",
        rf"\b(?:it(?:'?s| is)|use|try|with|as|creds?:?|login:?)\s+[\w.@-]+\s+/\s+{RUN}{STOPS}",
        r"://[\w.-]*:(?P<value>[^/|\n]+)@[\w.-]",
        r"\s(?:-u|--user)[ =]?[\w.-]+:(?P<value>[^\s\"']+(?:\s(?!https?:|-)[^\s\"']+){0,4})",
        rf"\b(?:with|as|using|user|account|log\w*\s+in)\s+[\w.@-]+[/:](?!/){RUN}{STOPS}",
        rf"\b(?:user(?:name)?|go\s+with|log\w*\s+in\s+(?:as|with))\s+[\w.@-]+(?:,|\s+and)\s+{RUN}{STOPS}",
        r"\b(?:log-?in|mysql\w*|sshpass|redis-cli|mongo\w*)\b[^|;\n]*\s(?:-p|-a|--password)[ =]?"
        r"(?P<value>[^\s\"'|;<>-][^\s\"'|;<>]*(?:\s(?![\w.]+\s*[<>|])[^\s\"'|;<>-]\S*){0,4})",
        rf"\b{SYSTEM}\b[^.;|]{{0,40}}?\b(?:wants|takes|expects|accepts|opens\s+with|unlocks\s+with)"
        rf"\s+(?!\d+\s*{UNITS}\b){RUN}{STOPS}",
        rf"\b(?:type|enter)\b[^.;|]*?\bis\s+{RUN}\s*[.!]?$",
        rf"\b(?:alarm|intercom|door|gate|padlock)\b[^.;:|]*:\s+{RUN}{STOPS}",
        r"https?://[^\s/]*hooks?[^\s/]*/\S*?(?P<value>[^\s/]+)(?=\s|$)",
        rf"(?:^|[,;:]|\band\b)\s*(?:key|pass|pw|psk|code|token)\s+{RUN}{STOPS}",
        rf"(?<![\w-])(?:{CREDENTIAL}|{FOREIGN})(?!\w)[^.!?:|]*:\s+{RUN}\s*[.!]?$",
        rf"(?<![\w-])(?:{CREDENTIAL}|{LOOSE})(?!\w)(?:\s+[\w.-]+){{1,9}}?\s+(?:is|=)\s+{RUN}"
        r"(?=\s*(?:$|[,;(|]|[.!?](?:\s|$)))",
    )
]
POINTS_AWAY = set(
    "the a an our your my its their his her this that these those it them one no any every each all"
    " both either in on at from under via by inside through into to only what whatever which who"
    " where how when if not never always still same different new another some".split()
)
CIPHER = lazy.compile(
    r"(?:aes|gpg|pgp|age|sops|kms|rsa|tls|ssl|bcrypt|argon2\w*|scrypt|sha|hmac|ed25519|chacha20|openssl"
    r"|libsodium|fernet)[\w-]*(?:\s+\S+)?",
    re.IGNORECASE,
)


RUN_ENDS = (
    r"(?:the|an?|our|your|my|its|his|her|their|this|that|these|those|for|to|on|in|at|of|with|by|from"
    r"|and|or|when|whenever|if|once|until|before|after|as|while|because|since|so|but|is|are|was|were"
    r"|be|has|have|every|each|must|should|will|can|never|always|not|it|here|there)"
)
RUN_WORD = rf"(?!(?:{RUN_ENDS}|{CREDENTIAL}|{FOREIGN}|{LOOSE})(?!\w))[^\s.,;:!?()\"'`|\[\]]+"
RUN_OF_WORDS = lazy.compile(rf"(?<![\w.]){RUN_WORD}(?:[ \t]+{RUN_WORD}){{0,7}}", re.IGNORECASE)


CODE_WORD = lazy.compile(
    r"\b(?:code|kod\w{0,2}|c\u00f3digo|codigo|codice|combinaison|combinaci\u00f3n|\u043a\u043e\u0434)\b",
    re.IGNORECASE,
)
VALUE_FIRST = lazy.compile(
    r"\W*(?P<value>\w\S*(?:\s+\S+){0,4}?)\s*(?:[,\u2013\u2014-]|\bis\b|=)+\s*"
    r"(?:(?:that'?s|this is|it'?s|that is|is)\s+)?(?:the|our|my|your)\b",
    re.IGNORECASE,
)
POINTED_AT = lazy.compile(
    r"\W*(?P<value>\w\S*(?:\s+\S+){0,4}?)\s*(?:<-+|<=|\bis\s+(?:what|the\s+one)\b)", re.IGNORECASE
)
OPENED = lazy.compile(
    rf"\b(?:{CREDENTIAL}|{LOOSE}|wi-?fi|vpn|webhook|signature|sign-?in|account)\b", re.IGNORECASE
)
BEFORE_A_VERB = set(
    "to must should will would can could may might not never always please then and or don't dont"
    " just only also we you they i who that which did do does have has had it one a the".split()
)


def ordinary(word, names=frozenset()):
    low = word.casefold()
    forms = {low, low.rstrip("s"), re.sub(r"ies$", "y", low), re.sub(r"es$", "", low)}
    if low in names or forms & rule_words():
        return True
    return bool(ACCESS.fullmatch(word)) or (len(low) == 1 and low.isalpha())


def says_a_pass(text):
    found = re.finditer(r"\b([A-Za-z]+)\s+pass\s+(?!on\b|in\b|through\b|before\b|when\b)\S", text)
    return any(
        not match[1].casefold().endswith("s") and match[1].casefold() not in BEFORE_A_VERB
        for match in found
    )


def opens_with_a_value(sentence):
    match = VALUE_FIRST.match(sentence)
    if match and STRICT.search(sentence, match.end()):
        return match.span("value")
    match = POINTED_AT.match(sentence)
    return match.span("value") if match and OPENED.search(sentence, match.end()) else None


def handed(sentence):
    for pattern in HANDED:
        for match in pattern.finditer(sentence):
            value = match.group("value").rstrip(".!?:")
            if not value:
                continue
            plain = value.casefold().split()
            if (
                plain[0] in POINTS_AWAY
                or KEPT_AT.search(value)
                or CIPHER.fullmatch(value)
                or FILE.fullmatch(value)
                or ENV_NAME.fullmatch(value.strip("$"))
                or ACCESS.search(plain[-1])
                or not withhold.is_value(value)
                or withhold.describes(value)
            ):
                continue
            yield match.start("value"), match.start("value") + len(value)


def mentions_access(text):
    text = HARMLESS.sub("it", withhold.DENIED.sub(" ", text or ""))
    if STRICT.search(text) or STRUCTURED.search(text) or EMBEDDED.search(text):
        return True
    if says_a_pass(text) or any(handed(text)):
        return True
    if CODE_WORD.search(text) and (FAR_LETTER.search(text) or FOREIGN_SMALL.search(text)):
        return True
    if opens_with_a_value(text):
        return True
    if any(GIVING.match(text, match.end()) for match in ACCESS.finditer(text)):
        return True
    return any(withhold.USERS[at].search(text) for at in (0, 1))


def where_kept(sentence):
    place = KEPT_AT.search(sentence)
    if not place:
        return len(sentence), len(sentence)
    named = [match.end() for match in ACCESS.finditer(sentence, 0, place.start())]
    if named and GIVES.search(sentence[named[0] : place.start()]):
        return len(sentence), len(sentence)
    end = PLACE_ENDS.search(sentence, place.end())
    return place.start(), end.start() if end else len(sentence)


def without_places(text):
    parts = SENTENCE.split(text)
    for at in range(0, len(parts), 2):
        start, end = where_kept(parts[at])
        parts[at] = parts[at][:start] + ("Vault" if start < end else "") + parts[at][end:]
    return "".join(parts)


def allowed(sentence):
    found = [match.span() for match in AMOUNT.finditer(sentence)]
    found += [match.span() for match in SIGNED.finditer(sentence)]
    found += [match.span() for match in STRICT.finditer(sentence)]
    found += [match.span() for match in re.finditer(re.escape(PLACEHOLDER), sentence)]
    found += list(withhold.users(sentence))
    for match in re.finditer(r"\S+", sentence):
        core = match.group().strip("\"'`.,;:!?()[]{}<>\u00ab\u00bb")
        if ENV_NAME.fullmatch(core) or FILE.fullmatch(core):
            found.append(match.span())
    return found


def stated(sentence):
    yield from handed(sentence)
    first = opens_with_a_value(sentence)
    if first and not withhold.describes(sentence[slice(*first)]):
        yield first
    names = withhold.users(sentence)
    for match in STRICT.finditer(sentence):
        link = STATED.match(sentence, match.end())
        if (
            link
            and link.span("tail") not in names
            and withhold.is_value(link.group("tail"))
            and not KEPT_AT.search(link.group("tail"))
        ):
            start, end = link.span("tail")
            quoted = re.match(r"\s*([\"'`])([^\"'`]+)\1", link.group("tail"))
            if quoted:
                start, end = start + quoted.start(2), start + quoted.end(2)
            run = sentence[start:end].split()
            if len(run) <= 5 and not withhold.describes(sentence[start:end]):
                yield start, end


def whole_runs(sentence, hidden):
    for run in RUN_OF_WORDS.finditer(sentence) if hidden else []:
        inside = [span for span in hidden if run.start() <= span[0] < run.end()]
        if inside:
            opens = not re.search(r"\w", sentence[: run.start()])
            yield (min(inside)[0] if opens else run.start()), run.end()


def closed(sentence, names=frozenset()):
    kept_from, kept_to = where_kept(sentence)
    fine = allowed(sentence)
    foreign = re.search(rf"(?<!\w)(?:{FOREIGN})(?!\w)", sentence, re.IGNORECASE)
    foreign = foreign or len(FOREIGN_SMALL.findall(sentence)) > 1
    hidden = [span for span in stated(sentence) if not kept_from <= span[0] < kept_to]
    for part in re.finditer(r"[^\W_]+", sentence):
        at = part.start()
        if kept_from <= at < kept_to or any(start <= at < end for start, end in fine):
            continue
        if not ordinary(part.group(), names) or (foreign and len(part.group()) > 1):
            hidden.append(part.span())
    for match in re.finditer(r"\S+", sentence):
        if ODD.search(match.group()) and any(
            match.start() <= start < match.end() for start, _ in hidden
        ):
            hidden.append(match.span())
    hidden += list(whole_runs(sentence, hidden))
    for match in LINKED.finditer(sentence) if hidden else []:
        start, end = match.span("tail")
        inside = [span for span in hidden if start <= span[0] < end]
        if inside:
            hidden.append((start, max(span[1] for span in inside)))
    for start, end in reversed(withhold.merged(sorted(hidden))):
        sentence = sentence[:start] + PLACEHOLDER + sentence[end:]
    mark = re.escape(PLACEHOLDER)
    return re.sub(rf"{mark}(?:[^\w\[\]]*{mark})+", PLACEHOLDER, sentence)


def guarded(sentences):
    found = [
        mentions_access(part) or (part.rstrip().endswith("?") and withhold.gives_access(part))
        for part in sentences
    ]
    near = list(found)
    for at, sentence in enumerate(sentences):
        size = len(sentence.split())
        if at and found[at - 1]:
            asked = sentences[at - 1].rstrip().endswith(("?", ":", "...", "\u2026"))
            near[at] = near[at] or asked or size <= 5 or bool(CONTINUES.match(sentence))
        if at > 1 and found[at - 2] and size <= 8:
            near[at] = near[at] or ":" in sentence
        if at + 1 < len(sentences) and found[at + 1] and size <= 5:
            near[at] = near[at] or bool(POINTS_BACK.match(sentences[at + 1]))
    return near


def fenced(text, names=frozenset(), before=""):
    if not text or not isinstance(text, str):
        return text
    parts = SENTENCE.split(text)
    spoken = parts[::2]
    near = guarded(spoken)
    told = SENTENCE.split(before)[::2] if before else []
    if len(told) == len(spoken):
        near = [now or then for now, then in zip(near, guarded(told))]
    spoken = [
        closed(part, names) if near[at] and part.strip() else part for at, part in enumerate(spoken)
    ]
    joined = [*parts]
    joined[::2] = spoken
    return "".join(joined)


GLUE = set("with by in from to at on of for as when until every per via after before only".split())


def is_value(tail, names):
    tail = re.sub(rf"^\s*(?:{DETERMINERS})\s+", "", tail, flags=re.IGNORECASE)
    if KEPT_AT.match(tail) or not tail.strip():
        return False
    fine = allowed(tail)
    given = [
        (match.start() == 0 or not re.search(r"\w", tail[: match.start()]))
        for match in re.finditer(r"[^\W_]+", tail)
        if not ordinary(match.group(), names)
        and not any(start <= match.start() < end for start, end in fine)
    ]
    plain = {word.casefold() for word in tail.split()}
    return bool(given) and (given[0] or (len(plain) <= 5 and not plain & GLUE))


def states_value(text, names=frozenset()):
    for sentence in SENTENCE.split(text or "")[::2]:
        plain = HARMLESS.sub("it", withhold.DENIED.sub(" ", sentence))
        for match in ACCESS.finditer(plain):
            link = STATED.match(plain, match.end())
            if link and is_value(link.group("tail"), names):
                return True
        for match in withhold.USED_CREDENTIAL.finditer(plain):
            if is_value(match.group("value"), names):
                return True
    return False
