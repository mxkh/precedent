import os
import re
from functools import lru_cache

from precedent import withhold, words

DICTIONARY = os.path.join(os.path.dirname(__file__), "dictionary.txt")
PLACEHOLDER = withhold.PLACEHOLDER

FOREIGN = (
    r"passwort\w*|kennwort\w*|zugangsdaten|contraseñas?|contrasenas?|clave|claves"
    r"|mot\s+de\s+passe|mots\s+de\s+passe|identifiants?|senhas?|wachtwoord\w*|hasło|haslo"
    r"|parola|lösenord|losenord|salasana|heslo|jelszó|парол\w*"
    r"|ключ\w*|токен\w*|секрет\w*"
    r"|логін\w*|логин\w*"
    r"|密码|密碼|パスワード|비밀번호"
)
WORD = (
    r"pass(?:words?|wds?|wrds?|phrases?|codes?|keys?|es)?|passwd|pwds?|pws?|pswds?|creds?"
    r"|credentials?|secrets?|tokens?|toks?|tkns?|keys?|apikeys?|(?-i:PINs?)|(?:the|a|my|your|our|its|their|card|sim|door|alarm)\s+pins?|logins?|log-?ins?"
    r"|sign-?ins?|logons?|auth\w*|otps?|totps?|mfa|2fa|seeds?|client_secret|access_key\w*"
    r"|api_key\w*|secret_\w+|\w+_(?:token|secret|password|key)s?|door\s+codes?|lock\s+codes?"
    r"|gate\s+codes?|alarm\s+codes?|backup\s+codes?|security\s+codes?|access\s+codes?"
)
ACCESS = re.compile(r"(?<!\w)(?:" + WORD + "|" + FOREIGN + r")(?!\w)", re.IGNORECASE)
STRUCTURED = re.compile(
    r"[\"']?\b(?:user|username|login|pass\w*|pwd|secret|token|key)\b[\"']?\s*[:=]"
)
EMBEDDED = re.compile(r"(?<![\w/])[A-Za-z][\w.-]*:[^\s@/]+@\w")
KEPT_AT = re.compile(
    r"\b(?:1password|bitwarden|lastpass|keepass\w*|dashlane|keychain|vault|secrets?\s+manager"
    r"|key\s+vault|parameter\s+store|ssm|doppler|infisical|env(?:ironment)?\s+var(?:iable)?s?"
    r"|\.env)\b",
    re.IGNORECASE,
)
GIVES = re.compile(
    r"\b(?:is|are|was|=)\s+(?!(?:in|at|under|kept|stored|held|from|inside|the\s+one\s+in)\b)\S"
    r"|:\s*\S",
    re.IGNORECASE,
)
ENV_NAME = re.compile(r"^\$?[A-Z][A-Z0-9]*_[A-Z0-9_]+$")
FIXED = set(
    "api cms vpn nas db ssh ci cd url uri http https aws gcp gke eks pr otp mfa pin id ids sso"
    " sql cli ui json yaml yml toml env kv dns tls ssl smtp ftp sftp iam k8s npm git github"
    " gitlab repo repos app apps config configs webhook webhooks staging prod dev qa uat"
    " localhost admin sudo root ops tenant endpoint endpoints bastion demo smoke login logins"
    " signin username usernames passcode passcodes pw pwd passwd creds cred tok toks 2fa totp"
    " backend frontend nginx docker kubernetes postgres mysql redis".split()
)
SENTENCE = re.compile(r"(?<=[.!?])\s+|\n+")


@lru_cache(1)
def dictionary():
    with open(DICTIONARY, encoding="utf-8") as file:
        return frozenset(file.read().split())


def mentions_access(text):
    text = withhold.DENIED.sub(" ", text)
    if ACCESS.search(text) or STRUCTURED.search(text) or EMBEDDED.search(text):
        return True
    return any(withhold.USERS[at].search(text) for at in (0, 1, 4))


def ordinary(word, names):
    low = word.casefold()
    if low in FIXED or low in names or ACCESS.fullmatch(word):
        return True
    if not word.isalpha() or not word.isascii():
        return False
    return low in dictionary() or words.stem(low) in dictionary()


def where_kept(sentence):
    place = KEPT_AT.search(sentence)
    if not place:
        return None
    named = [match.end() for match in ACCESS.finditer(sentence, 0, place.start())]
    if named and GIVES.search(sentence[named[0] : place.start()]):
        return None
    return place.start()


def closed(sentence, names=frozenset(), forced=False):
    if not forced and not mentions_access(sentence):
        return sentence
    users_at = withhold.users(sentence)
    kept_from = where_kept(sentence)
    out, last = [], 0
    for match in re.finditer(r"\S+", sentence):
        chunk = match.group()
        core = chunk.strip("\"'`.,;:!?()[]{}<>")
        if PLACEHOLDER in chunk:
            continue
        if kept_from is not None and match.start() >= kept_from:
            continue
        if ENV_NAME.match(core) and re.search(r"\b(?:env|var|variable)\b|\$", sentence, re.I):
            continue
        for part in re.finditer(r"[^\W_]+", chunk):
            at = match.start() + part.start()
            if kept_from is not None and at >= kept_from:
                continue
            if any(start <= at < end for start, end in users_at):
                continue
            if ordinary(part.group(), names):
                continue
            out.append(sentence[last:at])
            out.append(PLACEHOLDER)
            last = match.start() + part.end()
    out.append(sentence[last:])
    text = "".join(out)
    hidden = re.escape(PLACEHOLDER)
    return re.sub(rf"{hidden}(?:[^\w\s\[\]]*{hidden})+", PLACEHOLDER, text)


def fenced(text, names=frozenset(), forced=False):
    if not text or not isinstance(text, str):
        return text
    parts = re.split(r"((?<=[.!?])\s+|\n+|\s*\|\s*)", text)
    return "".join(
        closed(part, names, forced) if index % 2 == 0 else part for index, part in enumerate(parts)
    )
