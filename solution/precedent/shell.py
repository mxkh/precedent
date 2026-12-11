import re
from dataclasses import dataclass, field
from os.path import basename

KEYWORDS = {"if", "then", "elif", "else", "do", "while", "until", "!", "{", "}", "time"}
SHELLS = {"sh", "bash", "zsh", "dash", "ksh"}
WRAPPERS = {
    "builtin": "",
    "command": "",
    "doas": "uC",
    "env": "uCS",
    "exec": "a",
    "nice": "n",
    "nohup": "",
    "stdbuf": "ioe",
    "sudo": "ughpC",
    "timeout": "sk",
    "xargs": "nILPdsaE",
}
ASSIGNMENT = re.compile(r"(\w+)\+?=(.*)", re.DOTALL)
REDIRECT = re.compile(r"\d*(&>>|<<<|<<-|&>|<<|<>|<&|>&|>>|>\||<|>)")
DURATION = re.compile(r"[\d.]+[smhd]?")
EXEC_FLAGS = {"-exec", "-execdir", "-ok", "-okdir"}
MAX_DEPTH = 8


@dataclass
class Command:
    words: list = field(default_factory=list)
    redirects: list = field(default_factory=list)
    heredocs: list = field(default_factory=list)
    assignments: list = field(default_factory=list)
    via: tuple = ()
    source: str = ""
    start: int = -1
    end: int = -1

    @property
    def name(self):
        return basename(self.words[0]) if self.words else ""


class Parser:
    def __init__(self, text):
        self.text = text
        self.pos = 0
        self.commands = []
        self.comments = []

    def run(self, closer=""):
        current = Command()
        pending = []
        while self.pos < len(self.text):
            char = self.text[self.pos]
            redirect = self.redirect()
            if closer and char == closer:
                self.pos += 1
                break
            if char == "\n":
                self.pos += 1
                current = self.flush(current)
                self.read_heredocs(pending)
                pending = []
            elif char in " \t\r":
                self.pos += 1
            elif self.text.startswith("\\\n", self.pos):
                self.pos += 2
            elif char == "#":
                self.comments.append(self.pos)
                self.pos = self.find("\n")
            elif redirect:
                if current.end < 0:
                    current.end = self.pos
                self.pos = redirect.end()
                self.add_redirect(current, redirect.group(1), pending)
            elif char == "(":
                current = self.flush(current)
                self.pos += 1
                self.run(")")
            elif char in ";|&)":
                current = self.flush(current)
                self.pos += 1
            else:
                if current.start < 0:
                    current.start = self.pos
                current.words.append(self.word())
        self.flush(current)
        return self

    def flush(self, command):
        if command.words or command.redirects:
            end = self.pos if command.end < 0 else command.end
            source = self.text[max(command.start, 0) : end]
            command.source = source.strip(" \t\r\n;|&)")
            self.commands.append(command)
        return Command()

    def redirect(self):
        match = REDIRECT.match(self.text, self.pos)
        if match and match.group(1) in "<>" and self.text.startswith("(", match.end()):
            return None
        return match

    def add_redirect(self, command, operator, pending):
        while self.text.startswith((" ", "\t"), self.pos):
            self.pos += 1
        start = self.pos
        target = self.word()
        if operator in ("<<", "<<-"):
            quoted = any(mark in self.text[start : self.pos] for mark in "'\"\\")
            pending.append((command, target, operator == "<<-", quoted))
        elif operator == "<<<":
            command.heredocs.append(target)
        else:
            command.redirects.append((operator, target))

    def read_heredocs(self, pending):
        for command, delimiter, strip_tabs, quoted in pending:
            lines = []
            while self.pos < len(self.text):
                end = self.find("\n")
                line = self.text[self.pos : end]
                self.pos = min(end + 1, len(self.text))
                if (line.lstrip("\t") if strip_tabs else line) == delimiter:
                    break
                lines.append(line)
            body = "\n".join(lines)
            command.heredocs.append(body)
            if not quoted:
                inner = Parser(body)
                inner.quoted("")
                self.commands.extend(inner.commands)

    def find(self, char):
        index = self.text.find(char, self.pos)
        return len(self.text) if index < 0 else index

    def word(self):
        out = []
        while self.pos < len(self.text):
            char = self.text[self.pos]
            if char in "<>" and self.text.startswith("(", self.pos + 1):
                start = self.pos
                self.pos += 2
                self.run(")")
                out.append(self.text[start : self.pos])
            elif char in " \t\r\n;|&()<>":
                break
            elif char == "'":
                end = self.text.find("'", self.pos + 1)
                end = len(self.text) if end < 0 else end
                out.append(self.text[self.pos + 1 : end])
                self.pos = end + 1
            elif char == '"':
                self.pos += 1
                out.append(self.quoted('"'))
            elif char == "\\":
                following = self.text[self.pos + 1 : self.pos + 2]
                out.append("" if following == "\n" else following)
                self.pos += 2
            elif char in "$`":
                out.append(self.expansion(in_quotes=False))
            else:
                out.append(char)
                self.pos += 1
        return "".join(out)

    def quoted(self, closer):
        out = []
        while self.pos < len(self.text):
            char = self.text[self.pos]
            if closer and char == closer:
                self.pos += 1
                break
            if char == "\\":
                following = self.text[self.pos + 1 : self.pos + 2]
                escapes = {"\n": "", "$": "$", "`": "`", "\\": "\\", closer: closer}
                out.append(escapes.get(following, char + following))
                self.pos += 2
            elif char in "$`":
                out.append(self.expansion(in_quotes=True))
            else:
                out.append(char)
                self.pos += 1
        return "".join(out)

    def expansion(self, in_quotes):
        start = self.pos
        if self.text[start] == "`":
            end = start + 1
            while end < len(self.text) and self.text[end] != "`":
                end += 2 if self.text[end] == "\\" else 1
            inner = self.text[start + 1 : end].replace("\\`", "`")
            self.commands.extend(Parser(inner).run().commands)
            self.pos = end + 1
            return f"$({inner})"
        if self.text.startswith("$(", start):
            self.pos += 2
            self.run(")")
            return self.text[start : self.pos]
        if self.text.startswith("${", start):
            self.pos = min(self.find("}") + 1, len(self.text))
            return self.text[start : self.pos]
        if self.text.startswith("$'", start) and not in_quotes:
            return self.ansi_quoted()
        self.pos += 1
        return "$"

    def ansi_quoted(self):
        self.pos += 2
        out = []
        while self.pos < len(self.text) and self.text[self.pos] != "'":
            char = self.text[self.pos]
            if char == "\\":
                self.pos += 1
                char = self.text[self.pos : self.pos + 1]
                char = {"n": "\n", "t": "\t", "r": "\r"}.get(char, char)
            out.append(char)
            self.pos += 1
        self.pos += 1
        return "".join(out)


def after_wrapper(name, words):
    value_flags = WRAPPERS[name]
    index = 1
    while index < len(words):
        word = words[index]
        if word.startswith("-"):
            takes_value = len(word) == 2 and word[1] in value_flags
            index += 2 if takes_value else 1
        elif ASSIGNMENT.fullmatch(word) or (name == "timeout" and DURATION.fullmatch(word)):
            index += 1
        else:
            break
    return words[index:]


def shell_script(words):
    for index, word in enumerate(words[1:], 1):
        if re.fullmatch(r"-[a-zA-Z]*c[a-zA-Z]*", word):
            rest = [item for item in words[index + 1 :] if not item.startswith("-")]
            return rest[0] if rest else ""
    return ""


def exec_commands(command):
    words = command.words
    for index, word in enumerate(words):
        if word in EXEC_FLAGS:
            inner = []
            for item in words[index + 1 :]:
                if item in (";", "+"):
                    break
                inner.append(item)
            yield Command(words=inner, via=(*command.via, "find"))


def unwrap(command, depth):
    words = list(command.words)
    via = command.via
    source = command.source
    assignments = []
    while words:
        name = basename(words[0])
        assignment = ASSIGNMENT.fullmatch(words[0])
        if words[0] in KEYWORDS:
            source = re.sub(rf"^{re.escape(words[0])}\s+", "", source)
            words = words[1:]
            if name == "time":
                words = words[1:] if words[:1] == ["-p"] else words
        elif assignment:
            assignments.append(assignment.groups())
            words = words[1:]
        elif name in WRAPPERS:
            if name == "env":
                given = words[1 : len(words) - len(after_wrapper(name, words))]
                found = [ASSIGNMENT.fullmatch(word) for word in given]
                assignments += [match.groups() for match in found if match]
            words = after_wrapper(name, words)
            via = (*via, name)
        else:
            break
    plain = Command(words, command.redirects, command.heredocs, assignments, via, source)
    if plain.name in SHELLS:
        yield from simple_commands(shell_script(words), depth + 1)
        for body in command.heredocs:
            yield from simple_commands(body, depth + 1)
    elif plain.name == "eval":
        yield from simple_commands(" ".join(words[1:]), depth + 1)
    elif plain.name == "find":
        for inner in exec_commands(plain):
            yield from unwrap(inner, depth)
    yield plain


def simple_commands(text, depth=0):
    if depth > MAX_DEPTH:
        return
    for command in Parser(text).run().commands:
        yield from unwrap(command, depth)
