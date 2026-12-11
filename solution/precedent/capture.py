from precedent import detect, said, words

NOTE = (
    "Project memory: a convention, decision or limit the person states for this project, even in "
    "passing, reaches later sessions only if the skill precedent:remember is called with it, for "
    "example `Use ruff for formatting | why: black was slow`. One-off requests, questions and "
    "opinions are not recorded, and secret values never are."
)
POINTED_OUT = (
    'The person\'s message states: "{}" Nothing has recorded it. If it is meant to last, calling '
    "the skill precedent:remember with it keeps it for later sessions."
)
SECRET = (
    "The person's message seems to hold a secret value. The plugin keeps no secret value, and it "
    "does not belong in CLAUDE.md or a note either."
)
QUESTION = (
    "The person said: {} This is not recorded yet. If it is a lasting convention, the skill "
    "precedent:remember keeps it: `{}`. If it is a one-off or an opinion, one sentence saying so "
    "is enough."
)
SECRET_QUESTION = (
    "A statement of the person's was not recorded, because it may hold a secret value. If it is "
    "lasting, the skill precedent:remember accepts a pointer in its place, "
    "`Credentials for X: read from ENV_NAME`.{} Otherwise nothing more is needed."
)
SHOWN = 130
ASKED = 2


def shorten(text):
    return text if len(text) <= SHOWN else f"{text[: SHOWN - 3].rstrip()}..."


def pointer(call):
    names = call.gate.names()[:4]
    return f" Names in the .env file: {', '.join(names)}." if names else ""


def note(call, prompt):
    first = not call.state.get("started")
    found = detect.statements(prompt)
    safe = [(sentence, strong) for sentence, strong in found if not call.gate.check(sentence)]
    held = any(call.gate.check(part) for part in [*said.sentences(prompt), prompt])
    strong_count = sum(strong for _, strong in found)
    waiting = [sentence for sentence, strong in safe if strong]
    secret = held and strong_count > len(waiting)
    call.state.update(started=True, recorded=[], open=waiting, secret=secret, asked=False)
    if held:
        pointers = " `Credentials for X: read from ENV_NAME` can be recorded instead."
        return f"{SECRET}{pointers}{pointer(call)}"
    if safe:
        return POINTED_OUT.format(shorten(waiting[0] if waiting else safe[0][0]))
    return NOTE if first else ""


def record(call, line):
    call.state["recorded"] = [*call.state.get("recorded", []), line]
    call.state["secret"] = False


def is_covered(call, sentence):
    return any(
        max(words.coverage(line, sentence), words.coverage(sentence, line)) >= 0.5
        for line in call.state.get("recorded", [])
    )


def question(call):
    said_now = call.state.get("open", [])
    waiting = [sentence for sentence in said_now if not is_covered(call, sentence)]
    if len(call.state.get("recorded", [])) >= len(said_now):
        waiting = []
    if call.state.get("asked"):
        return ""
    if waiting:
        call.state["asked"] = True
        shown = " ".join(f'"{shorten(sentence)}"' for sentence in waiting[:ASKED])
        return QUESTION.format(shown, shorten(waiting[0]))
    if call.state.get("secret"):
        call.state["asked"] = True
        return SECRET_QUESTION.format(pointer(call))
    return ""
