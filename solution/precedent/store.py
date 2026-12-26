import datetime
import json
import os
import re
from dataclasses import dataclass, field

from precedent import lazy, withhold

RULES = ".claude/rules/precedent"
MOMENTS = ".claude/precedent/moments"
ARCHIVE = ".claude/precedent/archive"
STATE = ".claude/precedent/state.json"
FIELDS = ("id", "topic", "who", "when", "moment", "until", "until_date", "ban")
NAMES = {"when": "valid_from"}
NOBODY = "the person"
SLUG_LENGTH = 50
ATTRIBUTION = lazy.compile(r"^Why: (.*?)\.? Agreed (?:by|on) .*$", re.MULTILINE)
APPLIES = lazy.compile(r"^Applies (?:when|until): .*$", re.MULTILINE)


class Refused(Exception):
    pass


@dataclass
class Rule:
    text: str
    reason: str = ""
    who: str = ""
    when: str = ""
    paths: list = field(default_factory=list)
    moment: str = ""
    topic: str = ""
    until: str = ""
    until_date: str = ""
    ban: str = ""
    id: str = ""
    secret: str = ""

    @property
    def vouched(self):
        return self.secret == "none"


def flat(text):
    return " ".join(text.split())


def today():
    return datetime.date.today().isoformat()


def has_passed(date):
    try:
        return datetime.date.fromisoformat(date) < datetime.date.today()
    except ValueError:
        return False


def folder_of(rule):
    return MOMENTS if rule.moment or rule.until_date else RULES


def sentence(text):
    return text if text.endswith((".", "!", "?")) else f"{text}."


def derived(text):
    plain = " ".join(re.findall(r"[a-z0-9]+", text.casefold()))
    found = re.search(r'^id: "([a-z0-9-]+)"$', text, re.MULTILINE)
    if (
        found
        and f" {found.group(1).replace('-', ' ')} "
        in f" {plain.replace(found.group(1).replace('-', ' '), '', 1)} "
    ):
        text = text.replace(found.group(0), 'id: ""', 1)
    topic = re.search(r'^topic: "([^"\n]*)"$', text, re.MULTILINE)
    body = text.split("\n---\n", 1)[-1]
    if topic and set(re.findall(r"[a-z0-9]+", topic.group(1).casefold())) <= set(
        re.findall(r"[a-z0-9]+", body.casefold())
    ):
        text = text.replace(topic.group(0), 'topic: ""', 1)
    return text


def slug(text):
    words = re.findall(r"[a-z0-9]+", text.casefold())
    name = ""
    for word in words:
        longer = f"{name}-{word}" if name else word
        if len(longer) > SLUG_LENGTH:
            break
        name = longer
    return name or (words[0][:SLUG_LENGTH] if words else "rule")


def quoted(text):
    return json.dumps(text, ensure_ascii=False)


def body_of(rule):
    reason = rule.reason.rstrip(".") or "not given"
    agreed = f"Agreed by {rule.who or NOBODY} on {rule.when or today()}."
    lines = [sentence(rule.text), f"Why: {reason}. {agreed}"]
    if rule.moment:
        lines.append(f"Applies when: {sentence(rule.moment)}")
    if rule.until:
        until = rule.until.rstrip(".")
        date = f" ({rule.until_date})" if rule.until_date and rule.until_date not in until else ""
        lines.append(f"Applies until: {until}{date}.")
    return "\n".join(lines) + "\n"


def render(rule, extra=()):
    lines = ["---"]
    if rule.paths:
        lines.append("paths:")
        lines.extend(f"  - {quoted(path)}" for path in rule.paths)
    lines.extend(f"{NAMES.get(name, name)}: {quoted(getattr(rule, name))}" for name in FIELDS)
    if rule.vouched:
        lines.append(f"secret: {quoted(rule.secret)}")
    lines.extend(f"{name}: {quoted(value)}" for name, value in extra)
    return "\n".join([*lines, "---", body_of(rule)])


def unquoted(text):
    text = text.strip()
    try:
        value = json.loads(text)
    except ValueError:
        return text.strip("'\"")
    return value if isinstance(value, str) else text


def parse(text, name):
    fields, paths, body = {}, [], text
    match = re.match(r"---\n(.*?)\n---\n(.*)", text, re.DOTALL)
    if match:
        body = match.group(2)
        for line in match.group(1).splitlines():
            item = re.match(r"\s*- (.+)", line)
            pair = re.match(r"(\w+):\s*(.*)", line)
            if item:
                paths.append(unquoted(item.group(1)))
            elif pair:
                fields[pair.group(1)] = unquoted(pair.group(2))
    known = {item: fields.get(NAMES.get(item, item), "") for item in FIELDS}
    known["id"] = name
    attribution = ATTRIBUTION.search(body)
    reason = attribution.group(1) if attribution else ""
    shown = body[: attribution.start()] if attribution else body
    return Rule(
        text=flat(APPLIES.sub("", shown)),
        reason="" if reason == "not given" else reason,
        paths=paths,
        secret=fields.get("secret", ""),
        **known,
    )


class Store:
    def __init__(self, root, gate):
        self.root = os.path.realpath(root)
        self.gate = gate

    def folder(self, relative):
        path = os.path.join(self.root, relative)
        return path if os.path.realpath(path) == path else ""

    def read(self, relative):
        folder = self.folder(relative)
        if not folder or not os.path.isdir(folder):
            return []
        found = []
        for name in os.listdir(folder):
            file = os.path.join(folder, name)
            if not name.endswith(".md") or os.path.islink(file):
                continue
            try:
                with open(file, encoding="utf-8", errors="replace") as handle:
                    found.append(parse(handle.read(), name[: -len(".md")]))
            except OSError:
                continue
        return sorted(found, key=lambda rule: rule.id)

    def stored(self):
        return [*self.read(RULES), *self.read(MOMENTS)]

    def active(self):
        return [rule for rule in self.stored() if not has_passed(rule.until_date)]

    def archived(self):
        return self.read(ARCHIVE)

    def find(self, name):
        name = slug(name)
        rules = self.active()
        exact = [rule for rule in rules if rule.id == name]
        near = [rule for rule in rules if name in rule.id or rule.id in name]
        found = exact or (near if len(near) == 1 else [])
        return found[0] if found else None

    def file(self, rule):
        for relative in (RULES, MOMENTS):
            path = os.path.join(self.root, relative, f"{rule.id}.md")
            if os.path.isfile(path):
                return path
        return os.path.join(self.root, folder_of(rule), f"{rule.id}.md")

    def refusal(self, rule):
        parts = [getattr(rule, name) for name in (*FIELDS, "text", "reason")]
        check = self.gate.certain if rule.vouched else self.gate.check
        for part in (*parts, *rule.paths, body_of(rule)):
            code = check(part)
            if code:
                return code
        return ""

    def add(self, rule):
        for name in (*FIELDS, "text", "reason"):
            setattr(rule, name, flat(getattr(rule, name)))
        if not rule.vouched:
            for name in ("moment", "topic", "who"):
                setattr(rule, name, self.gate.fence(withhold.redact(getattr(rule, name))))
            for name in ("until", "text", "reason"):
                setattr(rule, name, self.gate.scrub(getattr(rule, name)))
        rule.text = sentence(rule.text)
        if not rule.who or "@" in rule.who or self.gate.check(rule.who):
            rule.who = NOBODY
        rule.when = rule.when or today()
        code = self.refusal(rule)
        if code:
            raise Refused(code)
        rule.id = self.free_name(slug(rule.text))
        self.write(folder_of(rule), rule.id, render(rule), rule.vouched)
        return rule

    def name_people(self):
        for rule in self.stored():
            if not rule.who:
                rule.who, rule.when = NOBODY, rule.when or today()
                try:
                    self.write(
                        os.path.dirname(os.path.relpath(self.file(rule), self.root)),
                        rule.id,
                        render(rule),
                        rule.vouched,
                    )
                except Refused:
                    continue

    def free_name(self, name):
        taken = {rule.id for rule in [*self.stored(), *self.archived()]}
        numbers = [name, *(f"{name}-{number}" for number in range(2, len(taken) + 3))]
        return next(item for item in numbers if item not in taken)

    def write(self, relative, name, text, vouched=False):
        check = self.gate.certain if vouched else self.gate.check
        codes = map(check, derived(text).splitlines())
        code = self.gate.known(text) or next(filter(None, codes), "")
        if code:
            raise Refused(code)
        folder = self.folder(relative)
        if not folder:
            raise Refused("linked-folder")
        os.makedirs(folder, exist_ok=True)
        self.replace(os.path.join(folder, f"{name}.md"), text if vouched else self.fenced(text))

    def fenced(self, text):
        head, mark, body = text.rpartition("\n---\n")
        lines = []
        for line in head.splitlines():
            field = re.match(r"(?!id:)(\w+: \"|\s+- \")(.*)(\")$", line)
            lines.append(
                f"{field[1]}{self.gate.fence(field[2])}{field[3]}" if field else line,
            )
        return "\n".join(lines) + mark + self.gate.fence(body)

    def replace(self, file, text):
        temporary = f"{file}.tmp"
        with open(temporary, "w", encoding="utf-8") as handle:
            handle.write(text)
        os.replace(temporary, file)

    def end(self, rule, because, replaced_by="", on=""):
        source = self.file(rule)
        extra = [("ended", on or today()), ("ended_because", flat(because))]
        extra.append(("replaced_by", replaced_by))
        if self.gate.check(because) or self.gate.check(replaced_by):
            extra[1:] = [("ended_because", "not given"), ("replaced_by", "")]
        self.write(ARCHIVE, rule.id, render(rule, extra), rule.vouched)
        os.remove(source)

    def state(self):
        file = os.path.join(self.root, STATE)
        try:
            with open(file, encoding="utf-8") as handle:
                found = json.load(handle)
        except (OSError, ValueError):
            return {}
        return found if isinstance(found, dict) else {}

    def save_state(self, state):
        if state == self.state():
            return
        text = json.dumps(state, indent=2, sort_keys=True) + "\n"
        folder = self.folder(os.path.dirname(STATE))
        if not folder or any(map(self.gate.check, text.splitlines())):
            return
        os.makedirs(folder, exist_ok=True)
        self.replace(os.path.join(self.root, STATE), self.gate.fence(text))
