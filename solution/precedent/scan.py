import os

from precedent import instructions, session, store


def strings(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for key, item in value.items():
            yield key
            yield from strings(item)
    elif isinstance(value, list):
        for item in value:
            yield from strings(item)


def cleaned(value, gate):
    if isinstance(value, dict):
        kept = {key: cleaned(item, gate) for key, item in value.items() if not gate.check(key)}
        return {key: item for key, item in kept.items() if item is not None}
    if isinstance(value, list):
        kept = [cleaned(item, gate) for item in value]
        whole = all(item is not None for item in kept)
        return kept if whole else [item for item in kept if item is not None]
    if isinstance(value, str):
        return None if gate.check(value) else gate.fence(value)
    return value


def first_code(gate, text):
    check = gate.certain if store.parse(text, "").vouched else gate.check_stored
    text = store.derived(text)
    parts = [text, *(line for line in text.splitlines() if line.strip())]
    return next((code for code in map(check, parts) if code), "")


def own_files(root):
    for relative in (store.RULES, store.MOMENTS, store.ARCHIVE):
        folder = os.path.join(root, relative)
        if os.path.realpath(folder) == folder and os.path.isdir(folder):
            for name in sorted(os.listdir(folder)):
                yield os.path.join(folder, name)


def scratch_files(data):
    folder = session.folder(data) if data else ""
    if folder and os.path.isdir(folder):
        for name in os.listdir(folder):
            if name.endswith(".json"):
                yield os.path.join(folder, name)


def scan_scratch(data, gate, state):
    if any(gate.known(text) for text in strings(state)):
        state.clear()
    for file in scratch_files(data):
        if any(gate.known(text) for text in strings(session.read(file))):
            os.remove(file)


def scan_instructions(root, gate, marks, vouched):
    def is_bad(line, ours):
        mark = instructions.mark(line)
        return mark in ours and (gate.certain(line) if mark in vouched else gate.check(line))

    removed = 0
    for name, ours in marks.items():
        removed += instructions.remove_lines(root, name, lambda line, ours=ours: is_bad(line, ours))
    return removed


def scan_own_files(root, gate):
    codes = []
    for path in own_files(root):
        try:
            with open(path, encoding="utf-8", errors="replace") as file:
                code = first_code(gate, file.read()) or gate.known(os.path.basename(path))
        except OSError:
            continue
        if code:
            os.remove(path)
            codes.append(code)
    path = os.path.join(root, store.STATE)
    if os.path.isfile(path) and any(gate.known(text) for text in strings(session.read(path))):
        os.remove(path)
        codes.append("state")
    return codes


def scan(root, data, gate, state=None):
    state = {} if state is None else state
    marks = dict(state.get("added", {}))
    vouched = set(state.get("vouched", []))
    codes = scan_own_files(root, gate)
    scan_scratch(data, gate, state)
    codes.extend(["instruction-line"] * scan_instructions(root, gate, marks, vouched))
    if codes:
        rules = store.Store(root, gate)
        kept = rules.state()
        purges = [{"code": code, "date": store.today()} for code in codes]
        kept["purges"] = [*kept.get("purges", []), *purges]
        rules.save_state(kept)
    return len(codes)
