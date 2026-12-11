import re

CREDENTIAL = re.compile(
    r"\b(?:pass(?:word|wd|phrase|code)s?|pwd|pw|pins?|secrets?|tokens?|credentials?|creds?"
    r"|api[ _-]?keys?|access[ _-]?keys?|private[ _-]?keys?|keys?|auth\w*|log(?:ged)?[ -]?in|logins?"
    r"|sign(?:ed)?[ -]?in|connection strings?|dsn)\b"
    r"|[A-Za-z0-9]+_(?:KEY|TOKEN|SECRET|PASS\w*|PWD)\b",
    re.IGNORECASE,
)


def sentences(text):
    return [part for part in re.split(r"(?<=[.!?;])\s+|\n+", text) if part.strip()]


def mentions_credential(sentence):
    return bool(CREDENTIAL.search(sentence))


def holds_value(text):
    return False
