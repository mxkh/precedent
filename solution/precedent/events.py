from precedent import (
    capture,
    deliver,
    edits,
    ending,
    enforce,
    lessons,
    said,
    session,
    skills,
    stale,
)
from precedent.scan import cleaned, scan

START_BUDGET = 790
STOP_BUDGET = 1100


def run_scan(call):
    return scan(call.root, call.data, call.gate, call.state)


def session_start(call):
    session.sweep(call.data)
    call.state.pop("seen", None)
    run_scan(call)
    call.store.name_people()
    ended = ending.at_start(call)
    dated = deliver.after_compaction(call)
    ended = "\n".join(part for part in (dated, ended) if part)
    outdated = stale.note(call, START_BUDGET - len(ended))
    return call.context("\n".join(part for part in (ended, outdated) if part))


def prompt(call):
    text = str(call.payload.get("prompt", ""))
    if call.payload.get("agent_id") or not said.own_words(text).strip():
        return None
    enforce.note_overrides(call, text)
    done = skills.typed(call, text)
    parts = [
        ending.with_prompt(call, text),
        deliver.with_prompt(call, text),
        done or capture.note(call, text),
    ]
    return call.context("\n\n".join(part for part in parts if part))


def before_tool(call):
    if call.tool == "Skill":
        return skills.before(call)
    return edits.before(call) or enforce.before(call) or deliver.before(call)


def after_tool(call):
    if call.tool == "Skill":
        return call.context(skills.after(call))
    edits.after(call)
    deliver.after(call)
    lessons.after(call)
    return call.context(stale.after(call))


def stop(call):
    run_scan(call)
    if call.payload.get("stop_hook_active") or call.payload.get("agent_id"):
        return None
    asked = ending.question(call) or capture.question(call)
    lesson = lessons.question(call)
    both = f"{asked}\n\n{lesson}" if asked and lesson else asked or lesson
    return call.context(both if len(both) <= STOP_BUDGET else asked)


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
    with session.opened(call.data, call.session_id, lambda s: cleaned(s, call.gate)) as state:
        call.state = state
        return handler(call)


def on_error(call):
    if call.event != "PreToolUse":
        return None
    ours = call.tool == "Skill" and str(call.input.get("skill", "")).startswith("precedent:")
    if ours or edits.touches_instructions(call):
        return call.deny("The plugin could not check this for secret values, so it is refused.")
    return None
