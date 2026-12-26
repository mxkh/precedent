import base64
import binascii
import os
import re
import subprocess
import urllib.parse
from functools import cached_property

from precedent import fence, lazy, shapes, spans, withhold, words

ENV_VALUE = "env-value"
SECRET_SHAPE = "secret-shape"
CREDENTIAL_VALUE = "credential-value"

SKIPPED_FOLDERS = {".git", "node_modules", ".venv", "venv", "__pycache__", "dist", "build"}
TEMPLATES = (".example", ".sample", ".template", ".dist")
MAX_FOLDERS = 2000
MAX_ENV_BYTES = 200_000
LONG_VALUE = 16
WINDOW = 8
WORD_WINDOW = 12
WINDOW_SIZE = 1500
WINDOW_OVERLAP = 200

FIXED_WORDS = {
    "true",
    "false",
    "yes",
    "no",
    "on",
    "off",
    "null",
    "none",
    "localhost",
    "development",
    "production",
    "staging",
    "test",
    "testing",
    "local",
    "debug",
    "info",
    "warn",
    "warning",
    "error",
    "default",
}
ASSIGNMENT = lazy.compile(r"^\s*(?:export\s+)?([A-Za-z_][\w.-]*)\s*[=:]\s*(.*)$")
URL_PASSWORD = lazy.compile(r"://[^/\s:@]*:([^/\s@]+)@")
SECRET_NAME = lazy.compile(r"KEY|TOKEN|SECRET|PASS|PWD|CRED|AUTH|DSN|PRIVATE", re.IGNORECASE)

SHAPES = [
    lazy.compile(pattern)
    for pattern in (
        r"\bsk-(?:ant-|proj-)?[A-Za-z0-9_-]{20,}",
        r"\b(?:sk|rk|pk|whsec)_(?:live_|test_)?[A-Za-z0-9]{16,}",
        r"\bgh[pousr]_[A-Za-z0-9]{20,}",
        r"\bgithub_pat_[A-Za-z0-9_]{20,}",
        r"\bglpat-[A-Za-z0-9_-]{16,}",
        r"\bnpm_[A-Za-z0-9]{30,}",
        r"\bhf_[A-Za-z0-9]{20,}",
        r"\b(?:AKIA|ASIA)[0-9A-Z]{16}",
        r"\bAIza[0-9A-Za-z_-]{30,}",
        r"\bya29\.[0-9A-Za-z_-]{20,}",
        r"\bSG\.[\w-]{16,}\.[\w-]{16,}",
        r"\bxox[abeprs]-[A-Za-z0-9-]{10,}",
        r"\bxapp-[A-Za-z0-9-]{10,}",
        r"\bshp(?:at|ss|ca)_[a-fA-F0-9]{20,}",
        r"\beyJ[\w-]{10,}\.[\w-]{10,}",
        r"-----BEGIN [A-Z ]*PRIVATE KEY",
        r"[A-Za-z][A-Za-z0-9+.-]*://[^/\s:@]*:[^/\s@]+@",
        r"[Bb]earer\s+[A-Za-z0-9._~+/-]{20,}",
        r"\b(?=[0-9a-fA-F]*\d)(?=[0-9a-fA-F]*[a-fA-F])[0-9a-fA-F]{32,}\b",
    )
]
SPACED = lazy.compile(r"(?<![^\s\"'(])(?:\S([ .\-_]))(?:\S\1){4,}\S(?!\S)")
ENCODED = lazy.compile(r"[A-Za-z0-9+/_-]{8,}={0,2}")


def walk(root):
    for seen, (folder, folders, files) in enumerate(os.walk(root)):
        if seen >= MAX_FOLDERS:
            return
        folders[:] = sorted(name for name in folders if name not in SKIPPED_FOLDERS)
        yield folder, folders, files


def env_files(root):
    for folder, _, files in walk(root):
        for name in sorted(files):
            is_env = name == ".env" or name.startswith(".env.") or name.endswith(".env")
            if is_env and not name.endswith(TEMPLATES):
                path = os.path.join(folder, name)
                if not os.path.islink(path):
                    yield path


def env_pairs(path):
    try:
        with open(path, encoding="utf-8", errors="replace") as file:
            text = file.read(MAX_ENV_BYTES)
    except OSError:
        return
    for line in text.splitlines():
        match = ASSIGNMENT.match(line)
        if not match:
            continue
        name, value = match.group(1), match.group(2).strip()
        if value[:1] in ("'", '"'):
            end = value.find(value[0], 1)
            value = value[1:end] if end > 0 else value[1:]
        else:
            value = re.split(r"\s+#", value)[0].strip()
        if value:
            yield name, value


def person(root):
    try:
        found = subprocess.run(
            ["git", "config", "user.name"],
            cwd=root,
            capture_output=True,
            text=True,
            timeout=3,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return ""
    return " ".join(found.stdout.split())


def squeeze(text):
    return re.sub(r"[\W_]+", "", text).casefold()


def is_shaped(value):
    letters = any(char.isalpha() for char in value)
    digits = any(char.isdigit() for char in value)
    plain = re.sub(r"[\w\s./:,-]", "", value)
    return (len(value) >= 8 and letters and digits) or bool(plain)


def is_url(value):
    return bool(re.match(r"[a-z][a-z0-9+.-]*://", value, re.IGNORECASE))


def decoded(token):
    found = []
    padded = token.replace("-", "+").replace("_", "/")
    padded += "=" * (-len(padded) % 4)
    for decode, source in ((base64.b64decode, padded), (binascii.unhexlify, token)):
        try:
            text = decode(source.encode()).decode("utf-8")
        except (ValueError, binascii.Error):
            continue
        if len(text) >= 5 and text.isprintable():
            found.append(text)
    return found


def readings(text):
    found = [text]
    unquoted = urllib.parse.unquote(text)
    if unquoted != text:
        found.append(unquoted)
    for match in SPACED.finditer(text):
        found.append(match.group(0).replace(match.group(1), ""))
    joined = re.sub(r"[\"']\s*\+\s*[\"']", "", text)
    if joined != text:
        found.append(joined)
    return found


def hidden_readings(text):
    found = readings(text)
    for match in ENCODED.finditer(text):
        found.extend(decoded(match.group(0)))
    return [*found, *(item[::-1] for item in found)]


def has_shape(text):
    return any(shape.search(text) for shape in SHAPES)


def windows(text, overlap=0):
    at = 0
    while len(text) - at > WINDOW_SIZE:
        end = text.rfind(" ", at + WINDOW_SIZE // 2, at + WINDOW_SIZE) + 1 or at + WINDOW_SIZE
        yield text[at:end]
        back = text.find(" ", end - overlap, end) + 1 if overlap else 0
        at = back or end
    yield text[at:]


class EnvValue:
    def __init__(self, name, value):
        self.name = name
        self.value = value
        self.squeezed = squeeze(value)
        shaped = is_shaped(value) and not is_url(value)
        self.strong = shaped or len(value) >= LONG_VALUE
        size = WINDOW if shaped else WORD_WINDOW
        size = min(size, max(4, (len(self.squeezed) + 1) // 2)) if shaped else size
        size = min(size, len(self.squeezed))
        if len(self.squeezed) < WINDOW:
            size = len(self.squeezed)
        if is_url(value):
            size = len(self.squeezed)
        last = len(self.squeezed) - size
        self.windows = {self.squeezed[at : at + size] for at in range(last + 1)}

    def overlaps(self, text):
        squeezed = squeeze(text)
        spoken = set(re.findall(r"[a-z]+", text.casefold()))
        return any(
            window in squeezed
            for window in self.windows
            if not (window.isalpha() and window in spoken and window != self.squeezed)
        )

    def stands_in(self, sentence):
        pattern = rf"(?<!\w){re.escape(self.value)}(?!\w)"
        return bool(re.search(pattern, sentence, re.IGNORECASE))


def is_worth_checking(name, value):
    is_port = value.isdigit() and name.upper().endswith("PORT")
    return len(value) >= 4 and value.casefold() not in FIXED_WORDS and not is_port


class Gate:
    def __init__(self, root, heard=None):
        self.root = root
        self.heard = heard

    @cached_property
    def said_parts(self):
        said = self.heard() if self.heard else []
        strange, parts = set(), set()
        for text in said:
            strange |= shapes.strange_words(text, self.names_here)
            parts |= shapes.parts_of_a_value(text, self.names_here)
        return parts | (strange if len(strange) > 1 else set())

    def holds_a_part(self, text):
        found = shapes.strange_words(text, self.names_here)
        if (
            len(found) > 1
            or (found and shapes.KEPT.search(text))
            or shapes.parts_of_a_value(text, self.names_here)
        ):
            return True
        odd = {word for word in found if not word.isalpha() or shapes.rarity(word) >= 5}
        around = words.stems(text) - {words.stem(word.casefold()) for word in odd}
        if odd and len(around) < 4:
            return True
        return bool(self.said_parts & set(shapes.WORD.findall(text)))

    @cached_property
    def values(self):
        found = []
        for name, value in self.pairs:
            inner = URL_PASSWORD.findall(value)
            found += [
                EnvValue(name, part) for part in (value, *inner) if is_worth_checking(name, part)
            ]
        return found

    @cached_property
    def pairs(self):
        return [pair for path in env_files(self.root) for pair in env_pairs(path)]

    @cached_property
    def names_here(self):
        found = set()
        for _, folders, files in walk(self.root):
            for name in (*folders, *files):
                found.update(piece.casefold() for piece in shapes.PIECE.findall(name))
        found.update(word.casefold() for word in person(self.root).split() if word.isalpha())
        return frozenset(found)

    def names(self):
        return list(dict.fromkeys(name for name, _ in self.pairs if SECRET_NAME.search(name)))

    def names_held_in(self, text):
        found = [value.name for value in self.values if value.value.casefold() in text.casefold()]
        return list(dict.fromkeys(found))

    def check(self, text):
        found = (self.check_part(part) for part in windows(text or "", WINDOW_OVERLAP))
        return next(filter(None, found), "")

    def check_part(self, text):
        text = withhold.paired_users_hidden(text or "")
        given = withhold.holds(text)
        text = text.replace(withhold.PLACEHOLDER, "it")
        known = self.known(text)
        if known:
            return known
        text = fence.without_places(text)
        if any(shapes.phrase(reading, self.names_here) for reading in readings(text)):
            return SECRET_SHAPE
        if self.holds_a_part(text):
            return SECRET_SHAPE
        if any(spans.introduces_value(sentence) for sentence in spans.sentences(text)):
            return CREDENTIAL_VALUE
        if given:
            return CREDENTIAL_VALUE
        return self.near_credential(text)

    def scrub(self, text):
        if text and len(text) > WINDOW_SIZE:
            return "".join(map(self.scrub, windows(text)))
        before, text = text, withhold.redact(text)
        if not text or not self.check(text):
            return self.fence(text, before)
        for found in sorted(set(withhold.LITERAL.finditer(text)), key=lambda m: m.start()):
            inside = found.group("code") or found.group("quoted") or ""
            if inside and self.check(inside):
                text = text.replace(inside, withhold.PLACEHOLDER)
        for word in re.findall(r"\S+", text):
            core = word.strip("\"'`.,;:!?()[]{}<>")
            pair = re.fullmatch(r"[A-Za-z][\w.-]*:([^\s@/]+)(?:@\S*)?", core)
            core = pair.group(1) if pair else core
            if core and withhold.PLACEHOLDER not in core and self.known(core):
                text = re.sub(rf"(?<!\S){re.escape(core)}", withhold.PLACEHOLDER, text)
        return self.fence(text, before)

    def fence(self, text, before=""):
        if isinstance(text, str) and len(text) > WINDOW_SIZE:
            return "".join(map(self.fence, windows(text)))
        return fence.fenced(text, self.names_here, before)

    def certain(self, text):
        stated = any(
            fence.states_value(part, self.names_here)
            for part in windows(text or "", WINDOW_OVERLAP)
        )
        return self.known(text) or (CREDENTIAL_VALUE if stated else "")

    def check_stored(self, text):
        if self.said_parts & set(shapes.WORD.findall(text)):
            return SECRET_SHAPE
        return self.known(text) or self.near_credential(text)

    def sure(self, text):
        held = any(value.strong and value.overlaps(text) for value in self.values)
        return ENV_VALUE if held else SECRET_SHAPE if has_shape(text) else ""

    def known(self, text):
        if not text:
            return ""
        for reading in hidden_readings(text):
            if any(value.strong and value.overlaps(reading) for value in self.values):
                return ENV_VALUE
        for reading in hidden_readings(text):
            if has_shape(reading):
                return SECRET_SHAPE
        if any(shapes.random_token(reading, self.names_here) for reading in readings(text)):
            return SECRET_SHAPE
        return ""

    def near_credential(self, text):
        for sentence in spans.sentences(text):
            near = spans.mentions_credential(sentence)
            if near and any(value.stands_in(sentence) for value in self.values):
                return ENV_VALUE
        return CREDENTIAL_VALUE if spans.holds_value(text) else ""
