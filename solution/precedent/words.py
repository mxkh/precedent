import re

HYPHEN = "-\u2010\u2011"
DASH = "\u2012\u2013\u2014\u2015\u2212\ufe58"
REASON_START = (
    "it|its|it's|they|this|that|these|those|because|since|otherwise|else|we|our|you|he|she"
    "|there|so|as|or|else|the|a|an|nobody|no|every|each|any"
)
DASH_BREAK = (
    rf"\s+[{HYPHEN}{DASH}]+(?=\s)|(?<=\w)[{HYPHEN}]+(?=\s)|(?<=\w)[{HYPHEN}]{{2,}}(?=\w)"
    rf"|(?<=\w)[{HYPHEN}](?=(?:{REASON_START})\b)"
    rf"|\s*[{DASH}]+"
)

ACTING = set(
    "use used uses using keep keeps leave leaves touch run runs avoid make add write put call "
    "change edit edits prefix end start skip answer reply say prefer stop never always "
    "don't dont do does not no only must should please be is are was were the a an to of for "
    "with in on at by from into and or but as it its this that these those all any every each "
    "alone directly again first ever anymore here there our your my their we you they".split()
)
STOP = set(
    "a about after all also always an and any are as at be been before but by can could did do "
    "does don done dont each either even ever every for from get go had has have here how "
    "i if in into is isn it its just keep let like make may me more must my need never new "
    "no not now of off on "
    "once one only or our out over please put should so some still such sure than that the their "
    "them then there these they thing things this those to too until up us use used using very was "
    "we were what when where which while who will with work would you your rule instead".split()
)
SUFFIXES = ("ations", "ation", "ings", "ing", "ers", "ied", "ies", "ed", "er", "es", "s", "e", "y")


def stem(word):
    if word.endswith("s") and not word.endswith("ss") and len(word) > 3:
        word = word[:-1]
    for suffix in SUFFIXES:
        if word.endswith(suffix) and len(word) - len(suffix) >= 3:
            return word[: -len(suffix)]
    return word


def tokens(text):
    return re.findall(r"[a-z0-9][a-z0-9_]*", text.casefold().replace("'", ""))


def stems(text):
    return {stem(word) for word in tokens(text) if word not in STOP and len(word) > 1}


def shared(left, right):
    return stems(left) & stems(right)


def coverage(part, whole):
    wanted = stems(part)
    return len(wanted & stems(whole)) / len(wanted) if wanted else 0.0
