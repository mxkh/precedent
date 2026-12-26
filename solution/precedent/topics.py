import re

from precedent import lazy, words

FAMILIES = {
    "formatter": r"\bformat(?:s|ted|ter|ting)?\b|\b(?:black|prettier|yapf|autopep8"
    r"|gofmt|rustfmt)\b",
    "linter": r"\blint(?:s|er|ing)?\b|\b(?:eslint|flake8|pylint|tslint)\b",
    "line length": r"\bline (?:length|width)\b"
    r"|\blines? (?:under|below|of|up to|at most|within)\b.*\d"
    r"|\b\d+[- ](?:characters?|chars?|columns?)\b",
    "indentation": r"\bindent\w*|\b(?:tabs|spaces)\b",
    "quotes": r"\b(?:single|double)[- ]quot",
    "semicolons": r"\bsemicolons?\b",
    "commit style": r"\bcommit (?:messages?|titles?|subjects?)\b",
}
CHOICES = {
    "package manager": "npm pnpm yarn bun pip pipenv poetry uv conda",
    "test runner": "jest vitest mocha pytest unittest nose jasmine rspec minitest phpunit pest",
    "date library": "moment dayjs date-fns luxon arrow pendulum",
    "http client": "axios fetch got requests httpx aiohttp superagent ky",
    "state library": "redux zustand mobx recoil jotai pinia vuex",
    "database": "postgres postgresql mysql mariadb sqlite mongodb mongo",
    "cache": "redis valkey memcached",
    "bundler": "webpack vite rollup parcel esbuild turbopack",
    "css": "tailwind bootstrap sass styled-components emotion",
    "web framework": "express fastify koa hono flask django fastapi",
    "orm": "prisma typeorm sequelize drizzle sqlalchemy knex",
    "id format": "uuid uuids ulid ulids nanoid",
}
CHOOSING = lazy.compile(
    r"\b(?:use|uses|using|prefer|with|on|to|over|not|instead of|than|pick|choose|is|are|run)\s+"
    r"(?:the\s+)?$",
    re.IGNORECASE,
)
RUNS_A_TASK = lazy.compile(
    r"\s+(?:run|test|install|ci|build|exec|publish|lint|start|audit)\b", re.IGNORECASE
)
SUBJECT = (
    r"(?:formatting|formatter|linting|linter|line (?:length|width)|indentation|indents?|quotes"
    r"|semicolons|package manager|packages|test runner|tests|testing|dates|date library|http client"
    r"|state library|database|db|cache|caching|bundler|css|styling|web framework|framework|orm|ids"
    r"|id format|commit (?:messages?|titles?))"
)
TOOLS = (
    "ruff biome black prettier yapf autopep8 gofmt rustfmt eslint flake8 pylint tslint "
    + " ".join(CHOICES.values())
).split()
TOOL = "(?:" + "|".join(re.escape(name) for name in sorted(TOOLS, key=len, reverse=True)) + ")"
CHOSEN = lazy.compile(rf"(?<![\w-]){TOOL}(?![\w-])", re.IGNORECASE)
VALUE = rf"(?:(?:the )?{TOOL}(?![\w-])|(?:two|four|eight|\d+)\b|(?:single|double|tabs|spaces)\b)"
PLAIN = lazy.compile(
    rf"^(?:(?:our|the|all) )?{SUBJECT}(?: (?:here|in this repo))?"
    rf"(?:\s*[:=]|\s+(?:is|are|runs?|goes?|uses?|done)(?: (?:on|with|through|via|by|in))?)"
    rf"\s+{VALUE}|^{TOOL} (?:for|does|handles) (?:the )?{SUBJECT}\b",
    re.IGNORECASE,
)
VERSION = lazy.compile(
    r"\b(python|node|php|ruby|java|go|rust|typescript|react|django|postgres)\s+"
    r"(?:version\s+)?v?\d",
    re.IGNORECASE,
)
NEGATION = lazy.compile(r"\b(?:never|not|no|don'?t|avoid|stop|without)\b|n't\b", re.IGNORECASE)
WEAK = words.stems("run file files code test tests stored store endpoint endpoints log push edit")


PLACE = lazy.compile(r"[\w.*@-]*/[\w./*@-]*|\b[\w-]+\.[a-z]{1,4}\b")
GUARD = lazy.compile(
    r"\b(?:touch|edit|chang|modif|delet|rewrit|frozen|alone|off[- ]limits|hands off|read-?only)",
    re.IGNORECASE,
)


def places(text):
    found = (place.strip("*./").removesuffix("/**") for place in PLACE.findall(text))
    return {place for place in found if place}


def topics(text):
    found = {name for name, pattern in FAMILIES.items() if re.search(pattern, text, re.IGNORECASE)}
    for name, members in CHOICES.items():
        for member in members.split():
            for match in re.finditer(rf"(?<![\w-]){member}(?![\w-])", text, re.IGNORECASE):
                before, after = text[: match.start()], text[match.end() :]
                if CHOOSING.search(before) and not RUNS_A_TASK.match(after):
                    found.add(name)
    found |= {f"{match.group(1).casefold()} version" for match in VERSION.finditer(text)}
    return found


QUOTED = lazy.compile(
    r"\[[^\]]*\]|`[^`]*`|\"[^\"]*(?:\"|$)|(?<!\w)'[^']*'(?!\w)|\([^)]*\)|\S*[=$\\]\S*|(?<!\S)-\S*"
)


def subject(text):
    found = sorted(topics(text))
    if found:
        return " and ".join(found)
    where = sorted(places(QUOTED.sub(" ", text)))
    if where:
        return " and ".join(where[:2])
    plain = re.findall(r"[A-Za-z][A-Za-z0-9-]*", QUOTED.sub(" ", text))
    kept = [word for word in plain if word.casefold() not in words.ACTING | words.STOP]
    return " ".join(kept[:3])


def is_plain_choice(text):
    return bool(PLAIN.search(text))


def same_choice(old, new):
    left, right = ({name.casefold() for name in CHOSEN.findall(text)} for text in (old, new))
    return bool(left & right) if left and right else certain(old, new)


def certain(old, new):
    return bool(topics(old) & topics(new))


def similar(old, new):
    left, right = places(old), places(new)
    if left and right:
        guarded = [bool(GUARD.search(text)) for text in (old, new)]
        if left.isdisjoint(right) or guarded[0] != guarded[1]:
            return False
        return guarded[0] or share_words(PLACE.sub(" X1 ", old), PLACE.sub(" X1 ", new), 0.5, 0.45)
    return share_words(old, new, 0.6, 0.4)


def share_words(old, new, most, least):
    left, right = words.stems(old), words.stems(new)
    both = left & right
    if len(both) < 2 or not both - WEAK:
        return False
    shares = sorted((len(both) / len(left), len(both) / len(right)))
    return shares[1] >= most and shares[0] >= least


def same_subject(old, new):
    return certain(old, new) or similar(old, new)


def same_meaning(old, new):
    left, right = words.stems(old), words.stems(new)
    return left == right and bool(NEGATION.search(old)) == bool(NEGATION.search(new))
