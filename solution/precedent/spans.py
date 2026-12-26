import re

from precedent import lazy

IDENTIFIER = r"[A-Za-z][A-Za-z0-9]*_(?:[A-Za-z0-9]+_)*(?:KEY|TOKEN|SECRET|PASS|PASSWORD|PWD)\b"
KEY_KINDS = "api|access|secret|private|signing|encryption|license|master|deploy|ssh|service"
STRONG = lazy.compile(
    rf"\b(?:{IDENTIFIER}"
    r"|pass(?:word|wd|phrase|code)|pwd|pw|creds?|credentials?"
    r"|(?:client|webhook|app|shared|signing)[ _-]secret|secret(?![ _-]key)"
    rf"|(?:{KEY_KINDS})[ _-]?key|(?:[a-z]+[ _-])?token"
    r"|(?:recovery|backup|door|access|security|one-time)[ _-]code|otp|connection string|dsn"
    r"|(?<=[,/] )pass(?= \w+$)|(?:the|our|my)\s+key(?=\s+(?:for|to)\b)"
    r"|pin(?=\s*(?:is|was|:|=|\d)\b)|pin[ _-](?:code|number)|(?-i:PIN)"
    r"|(?:the|our|my|your|a)\s+(?:\w+\s+)?pin)\b",
    re.IGNORECASE,
)
WEAK = lazy.compile(
    r"\b(?:pass(?:word|phrase|code|key)s|secrets|tokens|(?:api|access|private|ssh)[ _-]?keys|keys"
    r"|auth(?:entication|orization|enticate\w*|orize\w*)?|log(?:ged)?[ -]?in|logins?"
    r"|sign(?:ed)?[ -]?in)\b",
    re.IGNORECASE,
)

COMPOUND = set(
    "algorithm audit box bucket change changes check checks column endpoint entry env environment "
    "class client field fields file files flow form handling lexer name names object parser "
    "parsing generation generator hash hashes hashing header helper "
    "input length limit manager middleware module page policy prompt provider refresh request "
    "reset resets rotation rules scan scanner screen scanning service settings source storage "
    "store strength test tests type validation validator var variable variables vault".split()
)
FOLLOWS = set(
    "value values itself contents content string sit sits sat "
    "a about across after again all also always and any are as at be because before being belong "
    "belongs between both but by came can change changes come comes could do does during each "
    "either every expire expires fail fails for from gets go goes had has have if in inside "
    "instead into is it its last lasts lives loads match matches may might must need needs "
    "never no nor not of off on once only onto or out outside over per read reads returns rotate "
    "rotates shall should since so starts stay stays than that the then through to too under "
    "unless until use used uses via was we were when where which while who will with within "
    "without works would you isn't aren't wasn't weren't doesn't don't won't can't shouldn't "
    "mustn't hasn't haven't".split()
)
DESCRIBES = set(
    "daily weekly monthly yearly nightly hourly quarterly annually regularly often once twice "
    "soon later first about absent after also always at available because before built by "
    "checked cached "
    "confidential defined different empty encrypted expired fetched for from generated hashed "
    "held here hidden hashed if in injected inside invalid kept loaded logged long managed "
    "mandatory masked missing needed never not obtained on only optional out outside passed "
    "per private public read redacted refreshed required revoked rotated salted secret sensitive "
    "sent set shared short stored through under unique unset valid validated via when where "
    "with within added allowed approved asked audited based blank broken called changed "
    "compared created deleted denied derived disabled displayed documented enabled enforced "
    "entered expected exposed filtered given guarded handled hardcoded ignored imported injected "
    "issued limited listed locked mocked moved named owned parsed printed protected provided "
    "refused rejected removed renamed renewed replaced requested restricted returned reused "
    "reviewed saved scoped scanned signed skipped split stripped supplied supported tested "
    "tracked trimmed unused updated used verified wrapped written".split()
)
ADVERBS = set("actually again already always currently just now only simply still today".split())
ARTICLES = {"a", "an", "the", "our", "your", "whatever", "my", "any", "one", "same"}
PLACES = lazy.compile(
    r"\b(?:vault|1password|bitwarden|lastpass|keychain|keyring|manager|env|environment|variables?"
    r"|files?|secrets|settings|config\w*|headers?|cookies?|stores?|owner|team|request|response"
    r"|user|caller)\b",
    re.IGNORECASE,
)
POINTER = lazy.compile(
    r"\$\{?\w+\}?|<[\w -]+>|(?:process\.env|os\.environ)\S*"
    r"|(?=\S*[A-Z])[A-Z][A-Z0-9]*(?:_[A-Z0-9]+)+"
    r"|\.env\S*|[\w.-]*/[\w./*-]+|[\w-]+\.(?:json|ya?ml|toml|py|[jt]sx?|rb|go|php|md|ini|cfg|env)"
)
TECHNICAL = lazy.compile(
    r"oauth\d?|auth0|[hrep]s\d{3}|sha-?\d+|aes-?\d+\w*|rsa-?\d+|ed25519|x25519|argon2\w*|md5|2fa"
    r"|utf-?\d+\w*|base\d+\w*|http/?\d?|s3|ec2|[a-z]\d\d[a-z]|k8s|x\.?509|pkcs\d+|p-?256|v\d[\w.]*|1password"
    r"|\d+(?:ms|s|m|h|d|kb|mb|gb|px|min|hrs?|st|nd|rd|th|%)|\d+(?:-[a-z]+)+|[a-z]+-?\d"
    r"|\d{4}-\d\d-\d\d|[A-Z]{2,6}-\d+|[\d.,:x-]+|\w+@[\w.-]+",
    re.IGNORECASE,
)
QUALIFIER = (
    r"(?:\s+(?:for|on|in|of|at)\s+(?:(?:the|our|my|your)\s+)?[\w.-]+(?:'s)?(?:\s+[\w-]+){0,2}?)?"
)
LINK = lazy.compile(
    rf"(?:'s\b|{QUALIFIER}\s*(?:,\s*)?(?:which\s+)?(?:"
    r"(?:(?:should|must|will|can|has to|needs to)\s+(?:always\s+|now\s+)?be"
    r"|is|are|was|were|stays|remains|equals|becomes|being)\b(?:\s+set to\b)?"
    r"|:=|=|:|->|=>|→))\s*(?P<tail>.*)",
    re.IGNORECASE | re.DOTALL,
)
SET_TO = lazy.compile(rf"{QUALIFIER}\s+(?:back\s+)?to\s+(?P<tail>.*)", re.IGNORECASE | re.DOTALL)
SETTERS = lazy.compile(
    r"\b(?:set|change|changed|reset|switch|switched|update|updated)\b", re.IGNORECASE
)
USED_AS = lazy.compile(
    r"\b(?:use|using|type|enter|try|send|put|pass|give|it'?s|is|with)\s+(?P<value>.+?)\s+"
    r"(?:as|for|when asked for|if asked for|in|into)\s+(?:the\s+|our\s+|my\s+|your\s+|an?\s+)?"
    r"(?:[\w-]+\s+){0,2}?$",
    re.IGNORECASE,
)
IS_THE = lazy.compile(
    r"^(?P<value>.+?)\s+(?:is|are|=)\s+(?:now\s+|still\s+)?"
    r"(?:the|our|my|your|its|an?)\s+(?:[\w-]+\s+){0,2}?$",
    re.IGNORECASE,
)
PRONOUN = lazy.compile(
    r"\b(?:it['\u2019]s|it is|that'?s|they'?re|it should be|it was|now)\s+(?P<tail>.+)",
    re.IGNORECASE,
)
SUBJECTS = set(
    "this that it what where here there which he she we they you nobody jwt oauth oauth2 bcrypt "
    "argon2 vault mocks fixtures placeholders".split()
)
TOOLS = lazy.compile(
    r"(?:bcrypt|argon2\w*|scrypt|vault|1password|bitwarden|jwts?|oauth2?|sso|google|github|email"
    r"|test|fake|dummy|fixtures?|placeholders?|sessions?|cookies?|environment variables?|env vars?"
    r"|this|that|it|them|these|a|an|the)\b",
    re.IGNORECASE,
)
SYMBOLS = lazy.compile(r"\w[!@#$%^&*~+]+\w")


LATER_LINK = lazy.compile(
    r"\b(?:is|are|was|happens to be)\s+(?P<tail>.+)", re.IGNORECASE | re.DOTALL
)
PLURAL_LINK = lazy.compile(
    r"\b(?:pass(?:word|phrase|code)s|pins|api keys|access tokens|creds)"
    r"\s*(?:are|:|=)\s+(?P<tail>.+)",
    re.IGNORECASE,
)
SIGN_IN = lazy.compile(
    r"\b(?:log(?:ged|ging)?[ -]in|sign(?:ed|ing)?[ -]?in|authenticate|unlock)\b[^.;]*?"
    r"\b(?:with|use|using|as)\s+(?P<value>[^,.;]+)",
    re.IGNORECASE,
)
TYPED = lazy.compile(r"\b(?:type|enter|use|try|say|give)\s+(?P<value>[^,.;]+)", re.IGNORECASE)
APPOSED = lazy.compile(
    r"\b(?:it'?s|use|is|type|enter)\s+(?P<value>[^,]+),\s+(?:the|our|my|your)\s+(?:[\w-]+\s+){0,2}$",
    re.IGNORECASE,
)
DIGIT_CODE = lazy.compile(
    r"\b(?:code|combination|pin|number)\b.*\b(?:is|was|:|=)\s*\d{4,}", re.IGNORECASE
)
PAIR = lazy.compile(
    r"\b(?:admin|root|guest|demo|user)\s+/\s+\w+|(?<!\S)[\w.-]+:(?!//)[^\s/]{4,}", re.IGNORECASE
)
PAIR_CONTEXT = lazy.compile(
    r"\b(?:basic auth|log ?in|login|password|creds|credentials)\b", re.IGNORECASE
)
PROVIDERS = lazy.compile(
    r"(?:google|apple|okta|github|gitlab|microsoft|azure|sso|saml|oidc|oauth\w*|jwts?|email|e-mail"
    r"|magic|your|their|his|her|an?|the|our|test|passkeys?|webauthn|ldap|clerk|auth0|supabase"
    r"|firebase|cognito|keycloak)\b",
    re.IGNORECASE,
)


def sentences(text):
    return [part for part in re.split(r"(?<=[.;])\s+|\n+", text) if part.strip()]


def mentions_credential(sentence):
    return bool(STRONG.search(sentence) or WEAK.search(sentence))


def credential_form(subject, name):
    return f"Credentials for {subject}: read from {name}"


def bare(word):
    return word.strip("\"'`.,;:!?()[]{}")


def is_pointer(word):
    return bool(POINTER.fullmatch(bare(word)) or POINTER.fullmatch(word.strip("`\"'.,;:")))


def is_value_like(word):
    core = bare(word)
    if len(core) < 4 or is_pointer(word) or TECHNICAL.fullmatch(core) or "://" in core:
        return False
    if "=" in core:
        return is_value_like(core.rpartition("=")[2])
    letters = any(char.isalpha() for char in core)
    digits = any(char.isdigit() for char in core)
    return (letters and digits) or bool(SYMBOLS.search(core))


def command_holds_value(command):
    if STRONG.search(command) or re.search(r"\s(?:-u|--user)[ =]?\S+:\S", command):
        return True
    parts = re.split(r"[\s=]+", command)
    return any(is_value_like(part) for part in parts)


LOOKUP = set("see check ask look read fetch pull find get".split())
PLACE_WORDS = set("in at from under it".split())


def tail_is_harmless(tail):
    words = re.findall(r"\S+", tail)
    while words and bare(words[0]).casefold() in ADVERBS:
        words = words[1:]
    if not words:
        return True
    first = bare(words[0]).casefold()
    if is_pointer(words[0]) or first in DESCRIBES or first in COMPOUND:
        return True
    if first in LOOKUP and len(words) > 1 and bare(words[1]).casefold() in ARTICLES | PLACE_WORDS:
        return True
    if first in ARTICLES and len(words) > 1 and bare(words[1]).casefold() in DESCRIBES:
        return True
    if TOOLS.match(words[0]):
        return first not in ARTICLES or bool(PLACES.search(tail))
    if words[0][0] in "\"'`":
        return False
    if first in ARTICLES:
        return bool(PLACES.search(tail)) or any(is_pointer(word) for word in words)
    return False


DESCRIBED = lazy.compile(
    r"(?:the|our|my|your|its|this|that)\s+(?:[\w-]+\s+){0,2}[\w-]+", re.IGNORECASE
)


def object_is_harmless(value):
    clause = re.split(r"[|;:]", value)[-1].strip()
    described = DESCRIBED.fullmatch(clause)
    if described and (STRONG.search(clause) or WEAK.search(clause)):
        return True
    value = value.strip()
    return bool(TOOLS.match(value)) or is_pointer(value) or bare(value).casefold() in SUBJECTS


def follows_harmlessly(after):
    match = re.match(r"(\s*[(,]\s*|\s+)(\S+)", after)
    if not match:
        return True
    word = bare(match.group(2)).casefold().replace("\u2019", "'")
    if word in COMPOUND or word in FOLLOWS or is_pointer(match.group(2)):
        return True
    if "," in match.group(1):
        return word in DESCRIBES or not re.match(r"[^,]+,", after.lstrip(" ,"))
    return word in DESCRIBES


def strong_matches(sentence):
    for match in STRONG.finditer(sentence):
        following = re.match(r"\s+([\w-]+)", sentence[match.end() :])
        if sentence[: match.start()].endswith(("$", "${")):
            continue
        if not (following and following.group(1).casefold() in COMPOUND):
            yield match


def holds_value_near(sentence, match):
    if re.fullmatch(IDENTIFIER, match.group(0)) and re.search(
        r"\b(?:as|in|from|under|via|named|called|variable)\s+$", sentence[: match.start()], re.I
    ):
        return False
    lead = re.match(r"(?:the|our|my|your|an?)\s+", match.group(0), re.IGNORECASE)
    noun = match.start() + (lead.end() if lead else 0)
    before, after = sentence[:noun], sentence[match.end() :]
    link = LINK.match(after)
    if link:
        if not tail_is_harmless(link.group("tail")):
            return True
    elif SETTERS.search(before) and SET_TO.match(after):
        if not tail_is_harmless(SET_TO.match(after).group("tail")):
            return True
    elif not follows_harmlessly(after):
        return True
    later = None if link else LATER_LINK.search(after)
    if later and not tail_is_harmless(later.group("tail")):
        return True
    typed = TYPED.search(after)
    if typed and not object_is_harmless(typed.group("value")):
        return True
    for pattern in (USED_AS, IS_THE, APPOSED):
        found = pattern.search(before)
        if found and not object_is_harmless(found.group("value")):
            return True
    pronoun = PRONOUN.search(after)
    return bool(pronoun) and not tail_is_harmless(pronoun.group("tail"))


def sign_in_value(sentence):
    found = SIGN_IN.search(sentence)
    if not found:
        return False
    value = found.group("value").strip()
    return not (PROVIDERS.match(value) or object_is_harmless(value) or STRONG.match(value))


def looks_like_a_handover(sentence):
    plural = PLURAL_LINK.search(sentence)
    if plural and not tail_is_harmless(plural.group("tail")):
        return True
    pair = PAIR.search(sentence) and PAIR_CONTEXT.search(sentence)
    running = re.search(r"\b(?:npm|pnpm|yarn|bun|make|run)\b", sentence)
    if pair and not running:
        return True
    return bool(DIGIT_CODE.search(sentence)) or sign_in_value(sentence)


def holds_value(text):
    previous_strong = False
    for sentence in sentences(text):
        pronoun = PRONOUN.search(sentence)
        if previous_strong and pronoun and not tail_is_harmless(pronoun.group("tail")):
            return True
        if mentions_credential(sentence) and any(
            is_value_like(word) for word in re.findall(r"\S+", sentence)
        ):
            return True
        if looks_like_a_handover(sentence):
            return True
        matches = list(strong_matches(sentence))
        if any(holds_value_near(sentence, match) for match in matches):
            return True
        previous_strong = bool(matches)
    return False


INTRODUCING = (
    r"pass(?:word|phrase|code)|phrase|log[ -]?in|sign[ -]?in|credentials?"
    r"|combo|pin|secret|token|key"
)
NAMING = r"pass(?:word|phrase|code)s?|phrase|words|logins?|combo|pin|secret"
GLUE = set(
    "a an the our my your their its this that these those and or of for to in on at by with from "
    "is are was were be it as when where then there here now always never only every each".split()
)
DESCRIBING = set(
    "admin staging production prod dev development test testing qa deploy deployment root master "
    "main shared team vault db database api service sandbox new old current same usual default "
    "wifi ssh gpg sso vpn email mail app web mobile server account user guest temporary temp "
    "backup recovery local remote office door lab build release ci cd aws gcp azure github "
    "gitlab slack jira docker registry npm pypi page form flow screen manager field button policy "
    "rules length reset hash prompt box endpoint check one-time personal work right correct wrong "
    "real full long short strong weak first second last next previous own other".split()
)
VALUE_RUN = r"(?P<run>(?:[A-Za-z][A-Za-z'-]*\s+){1,5}?[A-Za-z][A-Za-z'-]*)"
NAMED_VALUE = lazy.compile(
    rf"\b(?:the|our|my|your|a|an|this|that)\s+{VALUE_RUN}\s+(?:{NAMING})\b", re.IGNORECASE
)
AFTER_NOUN = lazy.compile(
    rf"\b(?:passphrase|phrase|combo)\s+{VALUE_RUN}"
    r"(?=\s*(?:[.,;!?)]|$)|\s+(?:unlock\w*|opens?|gets?|lets?|works?|is|for)\b)",
    re.IGNORECASE,
)
LINKED_VALUE = lazy.compile(
    rf"\b(?:{INTRODUCING})"
    r"(?:\s+(?:here|there|(?:for|on|to|of)\s+(?:the\s+|our\s+)?[\w-]+(?:\s+[\w-]+){0,2}?))?\s*"
    r"(?:\b(?:is|are|was|were|becomes?)(?:\s+(?:now|still|called|named|set\s+to|changed\s+to))*\b"
    r"|\b(?:changed|set|moved|renamed)\s+to\b|:|=|\s-\s)\s*(?P<tail>[^.;!?]*)",
    re.IGNORECASE,
)
ACCESSED = lazy.compile(
    r"\b(?:log(?:ged)?\s?in|sign(?:ed)?\s?in|unlock\w*|get\s+(?:in|into)|authenticat\w*)\b"
    rf"[^.;]*?\b(?:with|using|via)\s+(?!(?:the|a|an|our|my|your|its|their)\b){VALUE_RUN}"
    r"(?=\s*(?:[.,;!?)]|$)|\s+(?:from|for|as|when|on|in|to|and|every|each)\b)",
    re.IGNORECASE,
)
RENAMED = lazy.compile(
    rf"\b(?:rename|change|set|reset|update)\w*\s+(?:the\s+|our\s+)?(?:[\w-]+\s+){{0,2}}?"
    rf"(?:{INTRODUCING})\s+to\s+{VALUE_RUN}",
    re.IGNORECASE,
)
ENTERED = lazy.compile(
    rf"\b(?:enter|type|paste|say|send|give)\s+{VALUE_RUN}\s+(?:when|if|whenever|at|to|into|as)\b",
    re.IGNORECASE,
)


DESCRIPTION = GLUE | set(
    "not never no required stored kept needed rotated set managed shared used missing expired "
    "changed empty optional mandatory secret private public sensitive valid invalid read loaded "
    "injected provided given available issued generated encrypted hashed held saved checked "
    "handled owned scoped revoked short long weak strong unique per must should can will may "
    "only also still".split()
)


def states_a_value(tail):
    first = re.findall(r"[\w'-]+", tail)
    return bool(first) and first[0].casefold() not in DESCRIPTION and not tail_is_harmless(tail)


def content_words(run):
    return [
        word
        for word in run.split()
        if word.casefold().strip("'") not in GLUE and word.casefold() not in DESCRIBING
    ]


def introduces_value(sentence):
    if not (
        STRONG.search(sentence)
        or WEAK.search(sentence)
        or re.search(rf"\b(?:{INTRODUCING})\b|\bunlock\w*|\bopens?\b", sentence, re.IGNORECASE)
    ):
        return False
    for match in NAMED_VALUE.finditer(sentence):
        run = match.group("run").split()
        if any(word.casefold() in GLUE for word in run):
            continue
        if len(content_words(match.group("run"))) >= 2:
            return True
    for match in AFTER_NOUN.finditer(sentence):
        run = match.group("run").split()
        plain = []
        for word in run:
            if word.casefold() in GLUE or word.casefold() in DESCRIBING:
                break
            plain.append(word)
        if len(plain) >= 2:
            return True
    for match in LINKED_VALUE.finditer(sentence):
        tail = match.group("tail").strip()
        if states_a_value(tail) and len(content_words(tail.split(",")[0])) >= 1:
            return True
    found = [*ENTERED.finditer(sentence), *ACCESSED.finditer(sentence), *RENAMED.finditer(sentence)]
    return any(len(content_words(match.group("run"))) >= 2 for match in found)
