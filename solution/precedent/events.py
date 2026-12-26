from precedent import (
    capture,
    deliver,
    edits,
    ending,
    enforce,
    keeper,
    lessons,
    said,
    session,
    skills,
    stale,
)
from precedent.scan import cleaned, scan

START_BUDGET = 790
STOP_BUDGET = 1100


REMOVED = (
    "Precedent removed {} because it seemed to hold a secret value. That is no longer kept "
    "anywhere and no longer applies. If it was a lasting rule, the skill precedent:remember keeps "
    "it again without the value."
)


def run_scan(call):
    return scan(call.root, call.data, call.gate, call.state)


def removed_note(call):
    kept = call.store.state()
    purges = kept.get("purges", [])
    told = kept.get("purges_told", 0)
    if len(purges) <= told:
        return ""
    kept["purges_told"] = len(purges)
    call.store.save_state(kept)
    fresh = purges[told:]
    lines = sum(purge.get("code") == "instruction-line" for purge in fresh)
    files = len(fresh) - lines
    named = [
        *([f"{files} kept rule{'s' if files > 1 else ''}"] if files else []),
        *([f"{lines} line{'s' if lines > 1 else ''} of an instruction file"] if lines else []),
    ]
    return REMOVED.format(" and ".join(named))


def session_start(call):
    session.sweep(call.data)
    call.state.pop("seen", None)
    run_scan(call)
    removed = removed_note(call)
    call.store.name_people()
    ended = ending.at_start(call)
    dated = deliver.after_compaction(call)
    ended = "\n".join(part for part in (dated, ended) if part)
    outdated = stale.note(call, START_BUDGET - len(ended))
    return call.context("\n".join(part for part in (removed, ended, outdated) if part))


def prompt(call):
    text = str(call.payload.get("prompt", ""))
    if call.payload.get("agent_id") or not said.own_words(text).strip():
        return None
    enforce.note_overrides(call, text)
    done = skills.typed(call, text)
    parts = [
        removed_note(call),
        ending.with_prompt(call, text),
        deliver.with_prompt(call, text),
        done or capture.note(call, text),
    ]
    return call.context("\n\n".join(part for part in parts if part))


def before_tool(call):
    if call.tool == "Skill":
        return skills.before(call)
    for check in (keeper.before, edits.before, enforce.before, deliver.before):
        try:
            found = check(call)
        except Exception:
            found = on_error(call) if check is edits.before else None
        if found:
            return found
    return None


def after_tool(call):
    if call.tool == "Skill":
        return call.context(skills.after(call))
    edits.after(call)
    deliver.after(call)
    enforce.after(call)
    lessons.after(call)
    notes = (ending.after_git(call), stale.after(call))
    return call.context("\n".join(note for note in notes if note))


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
