import datetime

from precedent.store import MOMENTS, RULES

BUDGET = 6000
NONE = "No rules are kept for this project yet."
HEAD = "Rules this project keeps, oldest first ({} in all):"


def age(when):
    try:
        days = (datetime.date.today() - datetime.date.fromisoformat(when)).days
    except ValueError:
        return ""
    return "today" if days < 1 else f"{days} day{'s' if days > 1 else ''} old"


def line(rule, state):
    stopped = state.get("breaks", {}).get(rule.id, 0)
    last = state.get("last_break", {}).get(rule.id, "")
    enforced = "stops the action, not broken yet" if rule.ban else "a reminder only"
    if stopped:
        times = "once" if stopped == 1 else f"{stopped} times"
        enforced = f"stopped a break {times}" + (f", last on {last}" if last else "")
    where = ", ".join(rule.paths) or rule.moment
    parts = [
        f"agreed by {rule.who or 'the person'} on {rule.when}",
        age(rule.when),
        f"for {where}" if where else "",
        f"until {rule.until}" if rule.until else "",
        enforced,
    ]
    return f"- `{rule.id}`: {rule.text} ({'; '.join(part for part in parts if part)})"


def text(call):
    rules = sorted(call.store.active(), key=lambda rule: (rule.when, rule.id))
    if not rules:
        return NONE
    state = call.store.state()
    shown = [HEAD.format(len(rules))]
    for at, rule in enumerate(rules):
        added = line(rule, state)
        if len("\n".join([*shown, added])) > BUDGET:
            shown.append(f"- {len(rules) - at} more in {RULES} and {MOMENTS}.")
            break
        shown.append(added)
    return "\n".join(shown)
