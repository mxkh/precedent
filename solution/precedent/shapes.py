import os
import re
from functools import lru_cache

from precedent import lazy
from precedent.words import STOP, stem

LETTERS = "abcdefghijklmnopqrstuvwxyz"
RARITY = (
    "94345758596242948342567768 35562788369267379346389958 28573893394489289463489959 "
    "36651667289475379447477959 46435567698443657234666579 37663379299378279354399959 "
    "38772754299354379357488959 28882899299566289474497939 45345559897442359533759795 "
    "28682767386767258757288888 36761666297464469635595959 27652779297377369855479939 "
    "24872899298746339857499959 37332527386675368732567978 65446647596332549244355788 "
    "39772883398387349244498959 67767678888677878656078888 26552767296555269544567949 "
    "48482783396546447832387959 38682793299578379355597949 44455659498332649323989799 "
    "28790789299978389868688889 26862683297574279447797878 36353595299769429762587346 "
    "46444657498333429433786776 28861777399578399957697945"
).split()
WORDS_FILE = os.path.join(os.path.dirname(__file__), "ordinary_words.txt")
SMALL = STOP | set(
    "was were be am because while during between without within via per than upon onto since "
    "though also see".split()
)
CHUNK = lazy.compile(r"[A-Za-z0-9]{8,}")
PIECE = lazy.compile(r"[A-Z]?[a-z]+|[A-Z]+|\d+")
GROUPED = lazy.compile(
    r"(?<![\w.-])[A-Za-z0-9]{2,8}(?:([-_.:])[A-Za-z0-9]{2,8})(?:\1[A-Za-z0-9]{2,8})+"
)
UUID = lazy.compile(r"\b[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}\b", re.IGNORECASE)
JOINED = lazy.compile(r"[A-Za-z0-9_-]{16,}")
NUMBERS = lazy.compile(
    r"(?<![\w.-])\d{3,}(?:[ -]\d{3,}){2,}(?![\w.-])|(?<!\d)(?!20\d{10}(?:\d\d)?(?!\d))\d{12,}(?!\d)"
)
PARTS = lazy.compile(
    r"\b(?:(?:first|second|third|other|last|next|one|final)\s+(?:half|part|piece|bit|chunk)"
    r"|halves|(?:half|part|piece)\s+(?:one|two|three|\d)|the rest(?: of it)? is)\b",
    re.IGNORECASE,
)
KEPT = lazy.compile(
    r"\b(?:hold on to|hang on to|keep hold of|something (?:to|for|you)|memori[sz]e|jot)\b"
    r"|:\s*[\"'`]?\w+[\"'`]?[.!]?\s*$",
    re.IGNORECASE,
)
GIVEN = lazy.compile(r"\b(?:is|are|goes|was|will be|becomes)\b|[:=]", re.IGNORECASE)
WORD = lazy.compile(r"(?<![\w./@#-])[A-Za-z0-9]{3,12}(?![\w/@(-]|\.\w)")
VERSIONED = lazy.compile(
    r"[A-Za-z]+\d{1,2}|\d+[a-z]{1,3}|[A-Z]{2,6}\d+|[A-Z]{2,}s?|v\d+\w*|[0-9a-f]{7}"
)
SYMBOLS = lazy.compile(r"[!#%^&*~$@?+]")
PHRASE = lazy.compile(
    r"(?<![\w@/'-])(?:[A-Za-z]{3,12}|\d{1,4})(?:([ _.-])(?:[A-Za-z]{3,12}|\d{1,4}))"
    r"(?:\1(?:[A-Za-z]{3,12}|\d{1,4}))+(?![\w/'-])"
)
ACCESS = lazy.compile(
    r"\b(?:pass\w*|phrase|words?|log\s?ins?|logins?|sign\s?ins?|signs?\s+in|unlock\w*|opens?"
    r"|vault|door|combo|code|pin|keys?|secrets?|tokens?|credentials?|access\w*|auth\w*"
    r"|gets?\s+(?:you\s+)?(?:in|into|past|through)|lets?\s+(?:you|us|me)\s+in|enter\w*)\b",
    re.IGNORECASE,
)
NAMING = lazy.compile(
    r"\b(?:(?:is|are|was|be|been|gets?)\s+(?:(?:now|still|also|officially|just)\s+)?"
    r"(?:called|named|known\s+as)|goes\s+by|go\s+by"
    r"|call(?:s|ed)?\s+(?:it|them|this|that|the\s+[a-z]+(?:\s+[a-z]+)?)|rename\w*\s+\S+(?:\s+\S+)?\s+to"
    r"|(?:dubbed|nicknamed|labell?ed|christened|retitled|renamed|titled|codenamed)"
    r"(?:\s+(?:the|our|this|that)\s+[a-z]+(?:\s+[a-z]+){0,3}?)?"
    r"|(?:nickname|name|rename|dub|label|title|christen)\s+(?:it|them|this|that|the\s+[a-z]+(?:\s+[a-z]+)?)"
    r"|(?:referred\s+to|tagged|branded|labell?ed|listed|filed|known)\s+as"
    r"|(?:carries|has|bears|got|gets|took|takes)\s+the\s+(?:code\s*)?name"
    r"|(?:code\s*name|codename|nickname|name)\s+(?:for\s+(?:the\s+|our\s+)?[a-z]+(?:\s+[a-z]+){0,2}\s+)?(?:is|was|will\s+be))\b",
    re.IGNORECASE,
)
DENIED = lazy.compile(
    r"\bnot\s+(?:a|an|any|the)?\s*(?:credentials?|secrets?|passwords?|passphrases?|tokens?|keys?)\b",
    re.IGNORECASE,
)
DETERMINER = lazy.compile(
    r"\b(?:the|a|an|our|my|your|this|that|its|their|his|her)\b", re.IGNORECASE
)
CAMEL = lazy.compile(r"(?<!\w)(?:[A-Z]?[a-z]{2,12})(?:[A-Z][a-z]{2,12}){2,}\d{0,4}(?!\w)")
KNOWN = lazy.compile(
    r"x86_64|(?:utf|sha|aes|base)\d+[a-z]{0,5}\d{0,3}|ed25519|x25519|v\d+(?:(?:alpha|beta|rc)\d+)?"
    r"|\d{8}T\d{4,6}Z?|arm64(?:v\d)?|\d+(?:px|ms|kb|mb|gb|rem|vh|vw)|(?:es|ecma)\d+",
    re.IGNORECASE,
)


@lru_cache(1)
def ordinary():
    with open(WORDS_FILE, encoding="utf-8") as file:
        found = file.read().split()
    return frozenset([*found, *(stem(word) for word in found)])


def is_ordinary(word, known=frozenset()):
    word = word.casefold()
    return bool({word, stem(word)} & ordinary()) or word in known or stem(word) in known


def rarity(text):
    text = re.sub(r"[^a-z]", "", text.casefold())
    steps = [int(RARITY[LETTERS.index(a)][LETTERS.index(b)]) for a, b in zip(text, text[1:])]
    return sum(steps) / len(steps) if steps else 0.0


@lru_cache(512)
def is_made_of_words(text):
    fewest = [0] + [len(text) + 1] * len(text)
    for end in range(1, len(text) + 1):
        for start in range(max(0, end - 14), end):
            part = text[start:end]
            if (len(part) >= 3 or part in STOP) and is_ordinary(part):
                fewest[end] = min(fewest[end], fewest[start] + 1)
    return fewest[-1] <= max(1, len(text) / 3.8)


def is_wordlike(piece, known=frozenset()):
    if is_ordinary(piece, known) or is_made_of_words(piece.casefold()):
        return True
    return 4 <= len(piece) <= 12 and rarity(piece) < 3.8


def letters_look_random(text):
    size = len(text)
    if size < 10 or is_made_of_words(text.casefold()):
        return False
    limit = 4.7 if size < 12 else 4.5 if size < 16 else 4.3
    return rarity(text) >= limit


def is_random_chunk(chunk, known=frozenset()):
    if chunk.casefold() in known or KNOWN.fullmatch(chunk):
        return False
    pieces = PIECE.findall(chunk)
    size, count = len(chunk), len(pieces)
    letters = re.sub(r"\d", "", chunk)
    long = [piece for piece in pieces if len(piece) > 2 and piece.isalpha()]
    worded = bool(long) and all(is_wordlike(piece, known) for piece in long)
    if chunk.isalpha():
        if count >= 5 and size / count < 2.6 and not worded:
            return True
        if size >= 18 and not worded and not is_made_of_words(chunk.casefold()):
            return True
        return letters_look_random(chunk) or (
            size >= 18 and rarity(chunk) >= 3.5 and not worded and not is_made_of_words(chunk)
        )
    if chunk.isdigit():
        return False
    numbers = [piece for piece in pieces if piece.isdigit()]
    if size >= 16 and len(numbers) >= 2 and count - len(numbers) >= 2:
        return True
    if size >= 16 and not worded:
        return True
    if (count >= 5 and size / count < 2.6) or (size >= 16 and count >= 7):
        return True
    if size >= 12 and count >= 4 and size / count <= 3.4 and not worded:
        return True
    if size >= 12 and len(letters) >= 8 and not worded and rarity(letters) >= 4.3:
        return True
    tail = re.fullmatch(r"([A-Za-z]{5,})\d{2,6}", chunk)
    return (
        bool(tail)
        and not is_ordinary(tail.group(1), known)
        and not is_made_of_words(tail.group(1).casefold())
    )


def is_random_group(text):
    parts = re.split(r"[-_.:]", text)
    joined = "".join(parts)
    mixed = [part for part in parts if len(part) >= 4 and len(PIECE.findall(part)) >= 2]
    if len(mixed) < 2 or any(is_ordinary(piece) for piece in PIECE.findall(joined)):
        return False
    return len(joined) >= 10 and len(joined) / len(PIECE.findall(joined)) < 3


def is_strange(word, known=frozenset()):
    if len(word) < 5 or is_ordinary(word, known) or KNOWN.fullmatch(word):
        return False
    if VERSIONED.fullmatch(word) or word.isdigit():
        return False
    if word.isalpha():
        return rarity(word) >= 4.6
    return not any(is_ordinary(piece, known) for piece in PIECE.findall(word) if len(piece) > 2)


def strange_words(text, known=frozenset()):
    return {word for word in WORD.findall(text) if is_strange(word, known)}


def unknown_words(text, known=frozenset()):
    return {word for word in WORD.findall(text) if not is_ordinary(word, known)}


def parts_of_a_value(text, known=frozenset()):
    given = PARTS.search(text) and GIVEN.search(text)
    return unknown_words(text, known) if given else set()


def is_random_join(text, known):
    parts = re.split(r"[-_]", text)
    joined = "".join(parts)
    pieces = [piece for part in parts for piece in PIECE.findall(part)]
    odd = [part for part in parts if len(part) >= 3 and not is_ordinary(part, known)]
    if not odd or (not re.search(r"\d", joined) and joined.islower()):
        return False
    if all(is_ordinary(piece, known) for piece in pieces if len(piece) >= 3 and piece.isalpha()):
        return len(joined) >= 14 and len(joined) / len(pieces) < 2.2
    strange = any(rarity(re.sub(r"\d", "", part)) >= 4.3 for part in odd if len(part) >= 5)
    strange = strange or any(
        rarity(part) >= 3.3 and len(PIECE.findall(part)) >= 4 for part in odd if len(part) >= 12
    )
    return len(joined) >= 14 and (strange or len(joined) / len(pieces) < 2.7)


def is_random_symbols(token):
    core = re.split(r"[=?]", token)[-1].strip("\"'`.,;:()[]{}<>*_")
    if len(core) < 7 or re.search(
        r"[/\\=|]|&&|^[$@#~%-]|\*\.|^[\w.-]+@[\w.-]+$|://|[()]|^\\+", core
    ):
        return False
    kinds = (r"[a-z]", r"[A-Z]", r"\d", SYMBOLS.pattern)
    if not SYMBOLS.search(core[:-1]) or re.fullmatch(r"[\w-]+@[~^]?[\d.x]+", core):
        return False
    return sum(bool(re.search(kind, core)) for kind in kinds) >= 3 and bool(re.search(r"\d", core))


def is_unusual(words, known):
    plain = [word for word in words if not word.isdigit()]
    for at in range(len(plain) - 2):
        three = plain[at : at + 3]
        if any(word.casefold() in SMALL for word in three):
            continue
        rare = sum(not is_ordinary(word, known) for word in three)
        if rare == 3 or (rare == 2 and all(word.islower() for word in three)):
            return True
    return False


def phrases(text, known=frozenset()):
    for match in PHRASE.finditer(text):
        yield re.findall(r"[A-Za-z]+", match.group(0)), match.group(0)
    for token in text.split():
        if re.search(r"[._-]", token.strip(".,;:")):
            for match in PHRASE.finditer(token):
                yield re.findall(r"[A-Za-z]+", match.group(0)), match.group(0)
    for match in CAMEL.finditer(text):
        pieces = PIECE.findall(match.group(0))
        if not any(is_ordinary(piece, known) for piece in pieces if piece.isalpha()):
            yield pieces, match.group(0)


def flips_case(text, known=frozenset()):
    letters = re.sub(r"[^A-Za-z]", "", text)
    flips = sum(a.islower() != b.islower() for a, b in zip(letters, letters[1:]))
    pieces = [piece for piece in PIECE.findall(text) if len(piece) >= 3 and piece.isalpha()]
    plain = sum(len(piece) for piece in pieces if is_ordinary(piece, known))
    return flips >= 5 and flips / max(len(letters), 1) >= 0.25 and plain * 2 < len(letters)


def random_token(text, known=frozenset()):
    plain = NUMBERS.search(text) or UUID.search(text)
    if plain:
        return plain.group(0)
    for match in CHUNK.finditer(text):
        if is_random_chunk(match.group(0), known):
            return match.group(0)
    for match in GROUPED.finditer(text):
        if is_random_group(match.group(0)):
            return match.group(0)
    for match in JOINED.finditer(text):
        if is_random_join(match.group(0), known):
            return match.group(0)
    for match in JOINED.finditer(text):
        if flips_case(match.group(0), known):
            return match.group(0)
    for token in text.split():
        if is_random_symbols(token):
            return token
    return ""


def without_names(text):
    parts = re.split(r"(?<=[.!?;])\s+|\n+", text)
    return " ".join(
        part if ACCESS.search(DENIED.sub(" ", part)) else names_dropped(part) for part in parts
    )


def plain_run(text):
    run = []
    for word in re.finditer(r"\s*(\S+)", text):
        raw = word.group(1)
        plain = raw.strip("\"'`.,;:!?")
        if not re.fullmatch(r"[A-Za-z]{3,12}", plain) or plain.casefold() in SMALL:
            break
        run.append(word)
        if raw.rstrip("\"'`.,;:!?") != raw:
            break
    return run


THINGS = set(
    "worker workers service services dashboard dashboards branch branches cluster clusters "
    "job jobs app apps team project repo repository server servers database bucket queue "
    "pipeline theme "
    "module package site bot board channel environment stack instance node pool region".split()
)
QUOTED_NAME = lazy.compile(
    r"\b(?:the|our|my|your|this|that|its|their)\s+([\"'`\u201c])"
    r"([A-Za-z]{3,12}(?:\s+[A-Za-z]{3,12}){1,5})[\"'`\u201d]\s+(?=[a-z]{3,})",
    re.IGNORECASE,
)


def names_dropped(text):
    text = QUOTED_NAME.sub(lambda match: match.group(0).replace(match.group(2), "thing"), text)
    found = []
    opening = re.match(r"\s*(?:from now on,?\s*)?", text, re.IGNORECASE)
    run = plain_run(text[opening.end() :])
    nouns = [at for at, word in enumerate(run) if word.group(1).casefold() in THINGS]
    if nouns and nouns[0] >= 2:
        found.append((opening.end(), opening.end() + run[nouns[0] - 1].end()))
    for lead in NAMING.finditer(text):
        run = plain_run(text[lead.end() :])
        if len(run) >= 2:
            found.append((lead.end(), lead.end() + run[-1].end()))
    for lead in DETERMINER.finditer(text):
        run = []
        for word in re.finditer(r"\s*(\S+)", text[lead.end() :]):
            plain = word.group(1).rstrip(".,;:!?")
            if not re.fullmatch(r"[a-z]{3,12}", plain) or plain in SMALL:
                break
            run.append(word)
            if plain != word.group(1):
                break
        if len(run) >= 4:
            found.append((lead.end(), lead.end() + run[-1].end()))
    joined = []
    for start, end in sorted(found):
        if joined and start <= joined[-1][1]:
            joined[-1] = (joined[-1][0], max(end, joined[-1][1]))
        else:
            joined.append((start, end))
    for start, end in reversed(joined):
        text = f"{text[:start]} thing{text[end:]}"
    return text


def phrase(text, known=frozenset()):
    text = without_names(text)
    return next((shown for words, shown in phrases(text, known) if is_unusual(words, known)), "")


def value_in(text, known=frozenset()):
    return random_token(text, known) or phrase(text, known)
