from precedent import instructions, subjects
from precedent.call import WRITES
from precedent.scan import scan

AGAIN = " If nothing in these lines is a secret value, the same edit goes through the next time."


def touches_instructions(call):
    if call.tool in WRITES:
        return bool(call.target) and instructions.is_instruction_file(call.target)
    return bool(instructions.MENTION.search(call.command))


def new_lines(call):
    old = str(call.input.get("old_string", ""))
    if call.tool == "Write":
        old = instructions.read(call.root, call.target)
    known = set(instructions.lines(old))
    text = str(call.input.get("new_string") or call.input.get("content") or "")
    return [line for line in instructions.lines(text) if line not in known]


def kept_lines(call):
    if call.tool == "Write":
        return instructions.lines(str(call.input.get("content", "")))
    gone = set(instructions.lines(str(call.input.get("old_string", ""))))
    again = set(instructions.lines(str(call.input.get("new_string", ""))))
    current = instructions.lines(instructions.read(call.root, call.target))
    return [line for line in current if line not in gone or line in again]


def before(call):
    if not touches_instructions(call):
        return None
    if call.tool in WRITES:
        new = new_lines(call)
        doubted = [line for line in [*new, "\n".join(new)] if call.gate.check(line)]
        if any(map(call.gate.certain, doubted)):
            return call.deny(call.secret_refusal())
        marks = {instructions.mark(line) for line in doubted}
        if marks - set(call.state.get("vouched", [])):
            call.state["vouched"] = sorted({*call.state.get("vouched", []), *marks})
            return call.deny(call.secret_refusal() + AGAIN)
        doubled = subjects.doubled_line(call, new, kept_lines(call))
        if doubled:
            return call.deny(doubled)
    call.state["snapshot"] = instructions.snapshot(call.root)
    return None


def after(call):
    before_marks = call.state.pop("snapshot", None)
    if before_marks is None:
        return
    marks = call.state.setdefault("added", {})
    for name, new in instructions.added(call.root, before_marks).items():
        marks[name] = sorted({*marks.get(name, []), *new})
    scan(call.root, "", call.gate, call.state)
