from precedent import capture, edits, enforce, said, session, skills
from precedent.scan import scan


def run_scan(call):
    return scan(call.root, call.data, call.gate, call.state)


def session_start(call):
    session.sweep(call.data)
    run_scan(call)


def prompt(call):
    text = str(call.payload.get("prompt", ""))
    if call.payload.get("agent_id") or not text.strip():
        return None
    said.note(call, text)
    enforce.note_overrides(call, text)
    done = skills.typed(call, text)
    return call.context(done or capture.note(call, text))


def before_tool(call):
    if call.tool == "Skill":
        return skills.before(call)
    return edits.before(call) or enforce.before(call)


def after_tool(call):
    if call.tool == "Skill":
        return call.context(skills.after(call))
    edits.after(call)


def stop(call):
    run_scan(call)
    if call.payload.get("stop_hook_active") or call.payload.get("agent_id"):
        return None
    return call.context(capture.question(call))


def session_end(call):
    run_scan(call)
    call.state.clear()


HANDLERS = {
    "SessionStart": session_start,
    "UserPromptSubmit": prompt,
    "PreToolUse": before_tool,
    "PostToolUse": after_tool,
    "PostToolUseFailure": after_tool,
    "Stop": stop,
    "SessionEnd": session_end,
}


def handle(call):
    handler = HANDLERS.get(call.event)
    if not handler:
        return None
    with session.opened(call.data, call.session_id) as state:
        call.state = state
        return handler(call)


def on_error(call):
    if call.event != "PreToolUse":
        return None
    ours = call.tool == "Skill" and str(call.input.get("skill", "")).startswith("precedent:")
    if ours or edits.touches_instructions(call):
        return call.deny("The plugin could not check this for secret values, so it is refused.")
    return None
