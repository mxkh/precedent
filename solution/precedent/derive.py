import datetime
import os
import re

from precedent import lazy, words
from precedent.instructions import MAX_FOLDERS
from precedent.privacy import SKIPPED_FOLDERS

EVERYWHERE = lazy.compile(
    r"\b(?:every\s*where|(?:the\s+)?(?:whole|entire)\s+(?:project|repo\w*|codebase)|all files"
    r"|project[- ]wide|this (?:project|repo\w*|codebase))\b",
    re.IGNORECASE,
)
LANGUAGES = {
    "python": "py",
    "typescript": "ts",
    "javascript": "js",
    "ruby": "rb",
    "rust": "rs",
    "go": "go",
    "java": "java",
    "php": "php",
    "sql": "sql",
    "css": "css",
    "scss": "scss",
    "html": "html",
    "markdown": "md",
    "shell": "sh",
    "bash": "sh",
    "yaml": "y*ml",
    "json": "json",
    "kotlin": "kt",
    "swift": "swift",
    "vue": "vue",
    "svelte": "svelte",
}
LANGUAGE_FILES = lazy.compile(
    rf"\b({'|'.join(LANGUAGES)})\s+(?:files?|scripts?|modules?)\b|^in\s+({'|'.join(LANGUAGES)})\b,?",
    re.IGNORECASE,
)
EXTENSION_FILES = lazy.compile(r"(?<![\w/*])\*?\.([A-Za-z]{1,5})\s+(?:files?|modules?)\b")
TOKEN = lazy.compile(r"(?<![\w:/.@])[\w.*@{},-]*[/*.][\w./*@{},-]*")
EDIT_VERBS = (
    r"(?:edit|touch|change|modify|update|rename|delete|remove|rewrite|alter|write to|add to"
    r"|commit to)(?:ing)?"
)
INSIDE = lazy.compile(
    rf"\b(?:in|under|inside|within|{EDIT_VERBS})\s+(?:(?:an?|the|any|anything|files?|existing|old|"
    r"our|all|in|under|inside|code|is)\s+)*$",
    re.IGNORECASE,
)
LEAVE_ALONE = lazy.compile(r"\b(?:leave|keep)\s+(?:the\s+)?$", re.IGNORECASE)
FOLDER_NOUN = lazy.compile(r"\s+(?:folder|directory|dir|module|package)\b", re.IGNORECASE)
GENERIC = {"src", "lib", "app", "test", "tests", "spec", "docs", "doc", "bin", "config", "build"}

MOMENT = lazy.compile(
    r"\b(?:when(?:ever)?|while|every time|any time)\s+"
    r"(?P<moment>(?:you(?:'re| are)?|we(?:'re| are)?|\w+ing)\s+[^,.;]+)",
    re.IGNORECASE,
)
DOCUMENTS = lazy.compile(
    r"\b(?P<moment>(?:commit messages?|release notes?|changelog entr(?:y|ies)|changelogs?"
    r"|(?:pr|pull request) (?:descriptions?|titles?|bod(?:y|ies))|code reviews?"
    r"|pull requests|prs))\b",
    re.IGNORECASE,
)

WEEKDAYS = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")
MONTHS = (
    "january february march april may june july august september october november december".split()
)
NUMBERS = dict(
    zip("one two three four five six seven eight nine ten couple".split(), [*range(1, 11), 2])
)
TODAY = lazy.compile(
    r"\bfor the rest of (?:today|the day)\b|\b(?:just|only|for) (?:for )?today\b"
    r"|\b(?:until |by |the )?end of (?:today|the day|day)\b|\btoday only\b"
    r"|\btoday\b(?!['\u2019]s)|\bthis (?:afternoon|evening)\b|\btonight\b",
    re.IGNORECASE,
)
STARTS = lazy.compile(
    r"\b(?:as of|since|starting|beginning|effective) (?:from )?(?:today|this \w+)\b"
    r"|\bfrom (?:today|this \w+) on(?:ward|wards)?\b",
    re.IGNORECASE,
)
WEEK = lazy.compile(
    r"\b(?:for the rest of|until the end of|end of|for) (?:the|this) week\b|\bthis week\b",
    re.IGNORECASE,
)
DAYS = lazy.compile(
    rf"\bfor the next\s+(\d+|{'|'.join(NUMBERS)})(?: of)?\s+(days?|weeks?)\b", re.IGNORECASE
)
UNTIL = lazy.compile(
    r"\b(?:until|till|'til|as long as it takes for)\s+(?P<end>.+?)"
    r"(?=,|;|\.(?:\s|$)|\s+(?:because|since|as)\s|\s+\||$)",
    re.IGNORECASE,
)
REASON = lazy.compile(
    r"(?:\bbecause(?: of)?|,\s*since|\bsince(?=\s+(?:the|our|we|it|they|there|this|that)\b)"
    r"|\bdue to|\bso that|\bas otherwise|\botherwise|(?P<label>\b(?:reason|why)\s*:))\s+"
    r"(?P<reason>.+)",
    re.IGNORECASE,
)
SENTENCE_END = lazy.compile(r"\.(?:\s|$)")
STOP_AFTER = lazy.compile(r",\s+(?:and|so|but)\s|;|\.(?:\s|$)")
QUOTES = {'"': '"', "\u201c": "\u201d", "`": "`"}


def reason_end(text, start, labelled=False):
    depth, closing = 0, ""
    for at in range(start, len(text)):
        char = text[at]
        if closing:
            closing = "" if char == closing else closing
        elif char in QUOTES and not text[at - 1 : at].isalnum():
            closing = QUOTES[char]
        elif char == "(":
            depth += 1
        elif char == ")":
            if depth == 0:
                return at
            depth -= 1
        elif depth == 0 and (SENTENCE_END if labelled else STOP_AFTER).match(text, at):
            return at
    return len(text)


def found_reason(text):
    match = REASON.search(text)
    if not match:
        return None
    end = reason_end(text, match.start("reason"), bool(match.group("label")))
    return match.start(), end, text[match.start("reason") : end].strip()


def folders(root):
    found = {}
    for seen, (folder, names, _) in enumerate(os.walk(root)):
        if seen >= MAX_FOLDERS:
            break
        names[:] = sorted(name for name in names if name not in SKIPPED_FOLDERS)
        names[:] = [name for name in names if not name.startswith(".")]
        for name in names:
            path = os.path.relpath(os.path.join(folder, name), root).replace(os.sep, "/")
            found.setdefault(name.casefold(), []).append(path)
    return found


def is_path(token, root):
    if token.startswith(("http", "-", "@", "/")) or "//" in token or not re.search(r"\w", token):
        return False
    full = os.path.join(root, token.rstrip("*").rstrip("/"))
    if os.path.exists(full) or "*" in token or token.endswith("/"):
        return True
    return bool(re.search(r"\w\.[A-Za-z]{1,5}$", token)) and not re.fullmatch(r"[\d.]+", token)


def as_pattern(token, root):
    token = token[2:] if token.startswith("./") else token
    if "*" in token:
        return token if "/" in token else f"**/{token}"
    full = os.path.join(root, token)
    if token.endswith("/") or os.path.isdir(full):
        return f"{token.rstrip('/')}/**"
    return token if "/" in token or os.path.exists(full) else f"**/{token}"


def path_tokens(text, root):
    clean = re.sub(r"\b[a-z][a-z0-9+.-]*://\S+", " ", text, flags=re.IGNORECASE)
    for match in TOKEN.finditer(clean):
        token = match.group(0).rstrip(".,")
        if token and is_path(token, root):
            yield match.start(), token, clean


def is_scope_position(before):
    before = before.rstrip("`\"'")
    return bool(INSIDE.search(before) or LEAVE_ALONE.search(before) or not before.strip())


def by_language(text):
    found = [f"**/*.{LANGUAGES[(m[1] or m[2]).casefold()]}" for m in LANGUAGE_FILES.finditer(text)]
    return found + [f"**/*.{match.group(1)}" for match in EXTENSION_FILES.finditer(text)]


def by_folder_name(text, root, anywhere):
    known = folders(root)
    for match in re.finditer(r"[A-Za-z][\w-]*", text):
        word = match.group(0).casefold()
        name = next((item for item in (word, f"{word}s") if item in known), "")
        before, after = text[: match.start()], text[match.end() :]
        named = FOLDER_NOUN.match(after)
        if not name or (name in GENERIC and not named and not anywhere):
            continue
        if text[match.end() :].startswith(("/", ".")) and not after.startswith(". "):
            continue
        if anywhere or named or is_scope_position(before):
            return [f"**/{os.path.basename(known[name][0])}/**"]
    return []


def unique(items):
    return list(dict.fromkeys(items))


def paths(text, where, root):
    if where and EVERYWHERE.search(where):
        return []
    if where:
        found = [as_pattern(token, root) for _, token, _ in path_tokens(where, root)]
        bare = where.strip()
        if not found and re.fullmatch(r"[\w-]+", bare) and os.path.isdir(os.path.join(root, bare)):
            found = [f"{bare}/**"]
        found = found or by_language(where) or by_folder_name(where, root, anywhere=True)
        if found:
            return unique(found)
        if not EVERYWHERE.search(where):
            return []
    found = [
        as_pattern(token, root)
        for start, token, clean in path_tokens(text, root)
        if is_scope_position(clean[:start])
    ]
    return unique(found or by_language(text) or by_folder_name(text, root, anywhere=False))


def moment(text, where, scope):
    if scope or (where and EVERYWHERE.search(where)):
        return ""
    if where:
        return re.sub(r"^(?:when(?:ever)?|while|in|for|on)\s+", "", where, flags=re.IGNORECASE)
    found = MOMENT.search(text) or DOCUMENTS.search(text)
    return found.group("moment").strip() if found else ""


def next_weekday(name, today):
    ahead = (WEEKDAYS.index(name) - today.weekday()) % 7 or 7
    return today + datetime.timedelta(days=ahead)


def calendar_date(text, today):
    iso = re.search(r"\b(\d{4})-(\d\d)-(\d\d)\b", text)
    month = "|".join(MONTHS) + "|" + "|".join(name[:3] for name in MONTHS)
    named = re.search(
        rf"\b(?:(?P<m1>{month})\s+(?P<d1>\d{{1,2}})(?:st|nd|rd|th)?"
        rf"|(?P<d2>\d{{1,2}})(?:st|nd|rd|th)?(?:\s+of)?\s+(?P<m2>{month}))\b",
        text,
        re.IGNORECASE,
    )
    try:
        if iso:
            return datetime.date(*map(int, iso.groups()))
        if named:
            word = (named["m1"] or named["m2"])[:3].casefold()
            number = [name[:3] for name in MONTHS].index(word) + 1
            found = datetime.date(today.year, number, int(named["d1"] or named["d2"]))
            return found if found >= today else found.replace(year=today.year + 1)
    except ValueError:
        return None
    return None


def dated(clause, today):
    day = re.fullmatch(
        rf"(?:the end of |next |this |end of )?({'|'.join(WEEKDAYS)})(?: \w+)?", clause.casefold()
    )
    if re.fullmatch(r"tomorrow(?: \w+)?", clause.casefold()):
        return today + datetime.timedelta(days=1)
    if clause.casefold() == "next week":
        return today + datetime.timedelta(days=6 - today.weekday())
    if re.fullmatch(r"(?:the )?end of (?:the|this) month", clause.casefold()):
        first = (today.replace(day=1) + datetime.timedelta(days=32)).replace(day=1)
        return first - datetime.timedelta(days=1)
    return next_weekday(day.group(1), today) if day else calendar_date(clause, today)


SIDE_REMARK = lazy.compile(
    r"\((?!\s*(?:until|till|through|for\s+\w+\s+(?:days?|weeks?))\b)[^)]*\)", re.I
)


def end(text, until, today):
    source = STARTS.sub(" ", SIDE_REMARK.sub(" ", until or text))
    if TODAY.search(source):
        return "the end of today", today.isoformat()
    if WEEK.search(source):
        sunday = today + datetime.timedelta(days=6 - today.weekday())
        return "the end of this week", sunday.isoformat()
    days = DAYS.search(source if not until else f"for {until}")
    if days:
        count = NUMBERS.get(days.group(1).casefold()) or int(days.group(1))
        count *= 7 if days.group(2).casefold().startswith("week") else 1
        shown = re.sub(r"^for\s+", "", days.group(0), flags=re.IGNORECASE)
        return shown, (today + datetime.timedelta(days=count)).isoformat()
    match = UNTIL.search(source)
    clause = match.group("end").strip() if match else until.strip()
    date = dated(clause, today) if clause else None
    return clause, date.isoformat() if date else ""


FILLER = lazy.compile(
    r"(?:(?<=[.,;:])\s*|\s+)(?:(?:this|that|it|which)(?:'s|\s+is|\s+was)?|we\s+do\s+(?:this|that|it)"
    r"|mainly|mostly|just|partly|simply|all|only|largely)$",
    re.IGNORECASE,
)


def reason(text):
    found = found_reason(text)
    return found[2] if found else ""


IMPERATIVE = lazy.compile(
    r"^(?:please\s+)?(?:use|run|keep|never|always|don'?t|do|avoid|prefer|add|put|name|write|make"
    r"|leave|skip|pin|call|set|start|stop|deploy|ship|test|check|format|lint|commit|push|merge"
    r"|rebase|squash|tag|install|build|import|export|open|close|ask|tell|let|stay|store|send"
    r"|read|follow|only|no)\b|\b(?:must|should|always|never|shall)\b",
    re.IGNORECASE,
)
SUBJECT = lazy.compile(
    r"^(?:the|our|we|it|they|this|that|its|their|my|your|these|those|[A-Z]{2,}\w*|[A-Z][a-z]+)\b"
)
FINITE = lazy.compile(
    r"^\S+(?:\s+\S+){0,2}?\s+(?:is|are|was|were|has|have|had|can'?t|cannot|won'?t|doesn'?t"
    r"|don'?t|didn'?t|keeps?|kept|\w+ed|\w{3,}s|said|told|wrote|made|ran|knew|gave|took)\b",
    re.IGNORECASE,
)


BARE_SUBJECT = lazy.compile(
    r"^(?!(?:and|or|then|but|so|also|plus|not|with|without|in|on|at|for|to|of|from)\b)"
    r"[a-z][\w./-]*\s+(?:is|are|was|were|has|have|had|can'?t|cannot|won'?t|don'?t|didn'?t|"
    r"broke|break|made|took|ran|went|lost|got|hit|kept|left|caused|\w+ed|overwrite|overwrites"
    r"|clobber|clobbers|reset|resets|drift|drifts|leak|leak?s|fail|fails|crash|crashes)\b"
    r"|^[A-Za-z][a-z]+s\s+(?!and\b|or\b)[a-z]+\s+[a-z]+\b",
    re.IGNORECASE,
)


RULE_HEAD = lazy.compile(
    r"^(?:please\s+)?(?:never|always|don'?t|do not|avoid|only|no|keep|use|run|leave|stop)\b"
    r"|\b(?:must|should|never|always|shall)\b",
    re.IGNORECASE,
)


TELLER = lazy.compile(
    r"^(?:[A-Z][a-z]+(?:\s+[A-Z][a-z]+)?(?:\s+(?:from|at|of|on)\s+(?:the\s+)?[A-Za-z][\w-]*)?)\s+"
    r"(?:says|said|notes|noted|explains|explained|mentioned|points out)(?:\s+that)?\s+"
)


CLAUSE_BREAK = lazy.compile(
    rf"(?:,(?:\s+so\b)?|\s+so\b|{words.DASH_BREAK}|:)\s*(?=\S)",
    re.IGNORECASE,
)


def reason_clause(clause, mark=""):
    clause = re.split(r",\s+so\s+", clause, maxsplit=1)[0]
    if IMPERATIVE.search(clause):
        return False
    if re.search(r"\bso\b", mark, re.IGNORECASE):
        return len(clause.split()) >= 2
    if re.search(f"[{words.HYPHEN}{words.DASH}]", mark) and FINITE.match(clause):
        return True
    return bool((SUBJECT.match(clause) and FINITE.match(clause)) or BARE_SUBJECT.match(clause))


def later_reason(text):
    found = re.split(r"(?<=[.!?])\s+", text.strip())
    for at, sentence in enumerate(found[1:], 1):
        clause = TELLER.sub("", sentence)
        if reason_clause(clause):
            rule = " ".join([*found[:at], *found[at + 1 :]])
            return rule.rstrip(".!? "), clause.rstrip(".!? ")
    for at, sentence in enumerate(found if len(found) > 1 else []):
        head, why = one_reason(sentence)
        if why:
            parts = [*found[:at], head.rstrip(".!? ") + ".", *found[at + 1 :]]
            return " ".join(parts).rstrip(".!? "), why
    return one_reason(text) if len(found) <= 1 else (text, "")


def one_reason(text):
    bracket = re.fullmatch(r"(?P<head>.*\S)\s*\((?P<why>[^()]+)\)\s*[.!?]?\s*", text, re.DOTALL)
    if bracket and RULE_HEAD.search(bracket["head"]) and reason_clause(bracket["why"].strip()):
        return bracket["head"].strip(), bracket["why"].strip().rstrip(".!? ")
    head, mark, rest = text.partition(";")
    if mark and rest.strip() and reason_clause(rest.strip()):
        return head.strip(), rest.strip().rstrip(".!? ")
    for match in CLAUSE_BREAK.finditer(text):
        clause, mark, rest = text[match.end() :].strip().partition(";")
        head = text[: match.start()].strip()
        if head.count("(") > head.count(")"):
            continue
        ruled = RULE_HEAD.search(head) or (
            re.search(r"\bso\b", match.group(0), re.IGNORECASE) and IMPERATIVE.search(head)
        )
        if "," not in match.group(0) and not ruled:
            continue
        if reason_clause(clause, match.group(0)):
            rest = rest.strip().rstrip(".!? ")
            return (f"{head}; {rest}" if rest else head), clause.strip().rstrip(".!? ")
    return text, ""


def split_reason(text):
    found = found_reason(text)
    if not found:
        return later_reason(text)
    start, end, why = found
    trailing = f" ,;:({words.HYPHEN}{words.DASH}"
    head = text[:start].rstrip(trailing)
    while FILLER.search(head):
        head = FILLER.sub("", head).rstrip(trailing)
    after = text[end:]
    tail = after.lstrip(" ,;.)")
    joint = "; " if after.lstrip(" ,.)").startswith(";") else " "
    rule = f"{head}{joint}{tail}".strip() if tail else head
    return (rule, why) if head else (text, "")
