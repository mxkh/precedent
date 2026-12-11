import fnmatch
import glob
import os
import re

from solution.precedent.shell import simple_commands
from tools.guards.git import git_call, options
from tools.guards.hook import deny, project_root, run

READERS = {
    "[",
    "[[",
    ":",
    "alias",
    "basename",
    "bat",
    "break",
    "case",
    "cat",
    "cd",
    "cksum",
    "cmp",
    "comm",
    "continue",
    "cut",
    "date",
    "declare",
    "diff",
    "dirname",
    "do",
    "done",
    "du",
    "echo",
    "egrep",
    "esac",
    "eval",
    "exit",
    "export",
    "false",
    "fgrep",
    "fi",
    "file",
    "fold",
    "for",
    "function",
    "grep",
    "head",
    "jq",
    "less",
    "ls",
    "local",
    "md5",
    "md5sum",
    "mkdir",
    "more",
    "nl",
    "od",
    "open",
    "popd",
    "printf",
    "pushd",
    "pwd",
    "read",
    "readlink",
    "realpath",
    "return",
    "rg",
    "select",
    "set",
    "sha1sum",
    "sha256sum",
    "shasum",
    "sort",
    "stat",
    "strings",
    "tail",
    "test",
    "tr",
    "tree",
    "true",
    "type",
    "uniq",
    "wc",
    "which",
    "xxd",
    "yq",
}
REMOVERS = {"rm", "rmdir", "shred", "srm", "trash", "truncate", "unlink"}
PLACERS = {"cp", "install", "ln", "mv", "rsync"}
APPENDERS = {"tee", "touch"}
WRITE_REDIRECTS = {">", ">>", ">|", "&>", "&>>", ">&", "<>"}
INTERPRETER = re.compile(r"(?:python|pypy|node|ruby|perl|php|deno|bun|osascript|[gm]?awk)[\d.]*")
CODE_WRITES = re.compile(
    r"write|unlink|remove|rename|replace\(|truncate|rmtree|shutil|copy"
    r"|open\([^)]*,\s*(?:mode\s*=\s*)?['\"][rwaxbt+]*[wax+]|['\"]>"
)
CODE_PATH = re.compile(r"[\w./~-]*\.worklog/[\w.-]+")
IN_PLACE = {"sed": r"-[nErsuz]*i.*|--in-place.*", "perl": r"-[a-z0]*i.*"}
VARIABLE = re.compile(r"\$(?:\{(\w+)[^}]*\}|(\w+))")
FRESH_NAME = re.compile(r"\$\([^)]*\b(?:date|mktemp)\b")
BRACES = re.compile(r"(.*?)\{([^{}]*,[^{}]*)\}(.*)", re.DOTALL)
SECTION = re.compile(r"<work-log>.*?</work-log>", re.DOTALL)
MAX_VALUES = 200

ENTRY = (
    "Rule: .worklog/ is append-only, so an existing entry is never changed or deleted. "
    "Why: the work log is part of the hand-in and has to show what happened as it happened. "
    "Instead: add a new entry."
)
INSTRUCTIONS = (
    "Rule: the <work-log> section of CLAUDE.md stays as it came. "
    "Why: the hackathon rules ask for it unchanged. "
)
IN_EDIT = INSTRUCTIONS + "Instead: change only the parts of CLAUDE.md outside that section."
IN_BASH = INSTRUCTIONS + (
    "A shell command can't show that the section survives, so use the Edit tool on the other parts."
)
UNCLEAR = (
    ENTRY + " This command mentions protected files and changes a path that can't be read "
    "from it, so spell the path out."
)


def key(path):
    return os.path.realpath(path).casefold()


class Protected:
    def __init__(self, root):
        self.root = root
        self.log = os.path.join(root, ".worklog")
        self.instructions = os.path.join(root, "CLAUDE.md")

    def is_instructions(self, path):
        return key(path) == key(self.instructions)

    def is_entry(self, path):
        inside = key(path).startswith(key(self.log) + os.sep)
        return inside and os.path.lexists(path) and not os.path.isdir(path)

    def holds_log(self, path):
        return (key(self.log) + os.sep).startswith(key(path).rstrip(os.sep) + os.sep)

    def names(self):
        entries = os.listdir(self.log) if os.path.isdir(self.log) else []
        relative = [".worklog", "CLAUDE.md", *(f".worklog/{name}" for name in entries)]
        return [*entries, *relative, *(f"./{name}" for name in relative)]


def sections(text):
    return SECTION.findall(text)


def read(path):
    with open(path, encoding="utf-8", errors="replace") as file:
        return file.read()


def file_reason(tool, data, cwd, files):
    path = os.path.join(cwd, data.get("file_path", ""))
    if files.is_entry(path):
        return ENTRY
    if not files.is_instructions(path) or not os.path.exists(path):
        return ""
    before = read(path)
    if tool == "Write":
        after = data.get("content", "")
    else:
        count = -1 if data.get("replace_all") else 1
        after = before.replace(data.get("old_string", ""), data.get("new_string", ""), count)
    return "" if sections(before) == sections(after) else IN_EDIT


def braces(word):
    match = BRACES.fullmatch(word)
    if not match:
        return [word]
    head, choices, tail = match.groups()
    return [item for choice in choices.split(",") for item in braces(head + choice + tail)]


class Script:
    def __init__(self, text, cwd, files):
        self.text = text
        self.cwd = cwd
        self.files = files
        self.variables = {}

    def reason(self):
        for command in simple_commands(self.text):
            found = self.command_reason(command)
            if found:
                return found
        return ""

    def command_reason(self, command):
        for name, value in command.assignments:
            self.variables[name] = self.substitute(value)
        for operator, target in command.redirects:
            if operator in WRITE_REDIRECTS:
                found = self.written([target])
                if found:
                    return found
        words, name = command.words, command.name
        if name == "for":
            values = [item for word in words[3:] for item in self.expand(word)]
            self.variables[words[1] if len(words) > 1 else ""] = values[:MAX_VALUES]
        elif name in ("cd", "pushd") and len(words) > 1:
            self.cwd = self.path(self.expand(words[-1])[0])
        call = git_call(command)
        if call:
            return self.git_reason(call)
        if name == "find":
            return self.find_reason(words[1:])
        if name in READERS or not name:
            return ""
        if "xargs" in command.via and not self.edits_nothing(name, words) and self.mentions():
            return UNCLEAR
        return self.change_reason(name, command)

    def edits_nothing(self, name, words):
        if name in IN_PLACE:
            return not self.in_place(name, words)
        return name in READERS or name == "git"

    def in_place(self, name, words):
        return any(re.fullmatch(IN_PLACE[name], word) for word in words[1:])

    def change_reason(self, name, command):
        words = command.words
        _, _, paths, values = options(words[1:], "t" if name in PLACERS else "")
        if name in REMOVERS:
            return self.removed(paths)
        if name in APPENDERS:
            return self.written(paths)
        if name in PLACERS:
            folders = values.get("-t", []) + values.get("--target-directory", [])
            sources = paths if folders else paths[:-1]
            targets = folders or paths[-1:]
            moved = self.removed(sources) if name == "mv" else ""
            return moved or self.placed(sources, targets)
        if name == "dd":
            return self.written([word[3:] for word in words if word.startswith("of=")])
        if name in IN_PLACE and self.in_place(name, words):
            return self.written(words[1:])
        if name == "sed":
            return ""
        if INTERPRETER.fullmatch(name):
            return self.code_reason(" ".join([*words[1:], *command.heredocs]))
        return self.touched([word.rpartition("=")[2] for word in words[1:]])

    def substitute(self, word):
        values = [word]
        for match in VARIABLE.finditer(word):
            name = match.group(1) or match.group(2)
            known = self.variables.get(name)
            if known is None and name in os.environ:
                known = [os.environ[name]]
            if known is not None:
                values = [value.replace(match.group(0), item) for value in values for item in known]
                values = values[:MAX_VALUES]
        return values

    def expand(self, word):
        out = []
        for value in self.substitute(word):
            for item in braces(value):
                matches = []
                if re.search(r"[*?\[]", item) and not re.search(r"[\s$]", item):
                    matches = [
                        match[len(self.cwd) + 1 :] if not os.path.isabs(item) else match
                        for match in glob.glob(self.path(item))
                    ]
                out.extend(matches or [item])
        return out or [word]

    def path(self, word):
        return os.path.join(self.cwd, os.path.expanduser(word))

    def mentions(self):
        text = self.text.casefold()
        in_log = (key(self.cwd) + os.sep).startswith(key(self.files.log) + os.sep)
        return in_log or ".worklog" in text or "claude.md" in text

    def altered(self, path):
        if self.files.is_entry(path):
            return ENTRY
        return IN_BASH if self.files.is_instructions(path) else ""

    def check(self, words, test):
        for word in words:
            for item in self.expand(word):
                if "$" in item:
                    if not FRESH_NAME.search(item) and self.mentions():
                        return UNCLEAR
                    continue
                found = test(self.path(item))
                if found:
                    return found
        return ""

    def written(self, words):
        return self.check(words, self.altered)

    def removed(self, words):
        return self.check(
            words, lambda path: self.altered(path) or (ENTRY if self.files.holds_log(path) else "")
        )

    def touched(self, words):
        def test(path):
            return self.altered(path) or (ENTRY if key(path) == key(self.files.log) else "")

        return self.check([word for word in words if "$" not in word], test)

    def placed(self, sources, targets):
        names = [
            os.path.basename(item.rstrip("/")) for word in sources for item in self.expand(word)
        ]

        def test(path):
            if os.path.isdir(path):
                found = [self.altered(os.path.join(path, name)) for name in names]
                return next(filter(None, found), "")
            return self.altered(path)

        return self.check(targets, test)

    def code_reason(self, code):
        if not CODE_WRITES.search(code):
            return ""
        if "claude.md" in code.casefold():
            return IN_BASH
        if ".worklog" not in code:
            return ""
        found = CODE_PATH.findall(code)
        only_new = found and not any(self.files.is_entry(self.path(item)) for item in found)
        return "" if only_new else ENTRY

    def find_reason(self, args):
        execs = ("-exec", "-execdir", "-ok", "-okdir")
        edits = "-delete" in args
        for index, arg in enumerate(args):
            if arg in execs:
                inner = args[index + 1 :]
                name = os.path.basename(inner[0]) if inner else ""
                edits = edits or not self.edits_nothing(name, inner)
        if not edits:
            return ""
        patterns = [
            args[index + 1]
            for index, arg in enumerate(args[:-1])
            if arg in ("-name", "-iname", "-path", "-ipath")
        ]
        negated = "!" in args or "-not" in args
        if patterns and not negated:
            names = self.files.names()
            if not any(fnmatch.fnmatch(name, pattern) for name in names for pattern in patterns):
                return ""
        starts = []
        for arg in args:
            if arg.startswith(("-", "!")):
                break
            starts.append(arg)
        return self.removed(starts or ["."])

    def git_reason(self, call):
        before = self.cwd
        self.cwd = self.path(call.folder)
        try:
            return self.git_change(call)
        finally:
            self.cwd = before

    def git_change(self, call):
        short, long, paths, _ = options(call.args, "")
        if call.subcommand in ("rm", "mv"):
            moved = self.removed(paths)
            return moved or (self.placed(paths[:-1], paths[-1:]) if call.subcommand == "mv" else "")
        if call.subcommand in ("checkout", "restore"):
            return self.touched(paths)
        if call.subcommand == "clean":
            forced = "f" in short or "--force" in long
            dry = "n" in short or "--dry-run" in long
            return self.removed(paths or ["."]) if forced and not dry else ""
        if call.subcommand == "stash":
            saving = not paths or paths[0] in ("push", "save")
            everything = {"-u", "-a", "--include-untracked", "--all"}.intersection(call.args)
            return ENTRY if saving and everything else ""
        return ""


def reason(tool, data, cwd, root):
    files = Protected(root)
    if tool in ("Edit", "Write"):
        return file_reason(tool, data, cwd, files)
    if tool == "Bash":
        return Script(data.get("command", ""), cwd, files).reason()
    return ""


def decide(payload):
    root = project_root()
    return reason(payload["tool_name"], payload["tool_input"], payload.get("cwd", root), root)


if __name__ == "__main__":
    run(decide, deny)
