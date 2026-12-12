import re

from precedent import derive, paths, words
from precedent.call import WRITES
from precedent.shell import simple_commands
from precedent.writes import in_folders, written_paths

GENERIC_STEMS = words.stems(
    "write writing note notes message messages description descriptions title body entry entries "
    "doing making creating adding running file files code new"
)
PROMPT_BUDGET = 700
DENY_BUDGET = 560
START_BUDGET = 400


def seen(call):
    return call.state.get("seen", [])


def mark(call, rules):
    call.state["seen"] = sorted({*seen(call), *(rule.id for rule in rules)})


def unseen(call):
    given = seen(call)
    return [rule for rule in call.store.active() if scoped(rule) and rule.id not in given]


def scoped(rule):
    return rule.paths or rule.moment or rule.until_date


def names_pattern(pattern, prompt, tokens, spoken):
    if any(paths.matches(pattern, token) for token in tokens):
        return 2
    extension = re.search(r"\*\.(\w+)$", pattern)
    if extension:
        languages = [word for word, item in derive.LANGUAGES.items() if item == extension[1]]
        return 1 if any(word in words.tokens(prompt) for word in languages) else 0
    fixed = [part for part in pattern.split("/") if part and "*" not in part]
    if not fixed:
        return 0
    if fixed[-1].casefold() in derive.GENERIC:
        return 0
    if "." in fixed[-1]:
        return 2 if fixed[-1].casefold() in prompt.casefold() else 0
    return 1 if words.stem(fixed[-1].casefold()) in spoken else 0


def names_moment(moment, spoken):
    wanted = words.stems(moment)
    wanted = (wanted - GENERIC_STEMS) or wanted
    return 1 if wanted and len(wanted & spoken) / len(wanted) >= 0.5 else 0


def relevance(rule, prompt, tokens):
    spoken = words.stems(prompt)
    ranks = [names_pattern(pattern, prompt, tokens, spoken) for pattern in rule.paths]
    if rule.moment:
        ranks.append(names_moment(rule.moment, spoken))
    return max([*ranks, 1 if rule.until_date else 0])


def line(rule):
    why = f" Why: {rule.reason.rstrip('.')}." if rule.reason else ""
    where = ", ".join(rule.paths) or rule.moment
    end = rule.until_date or rule.until.rstrip(".")
    parts = [f"Applies to: {where}" if where else "", f"until {end}" if end else ""]
    limits = ", ".join(part for part in parts if part)
    who = f" Agreed by {rule.who}." if rule.who else ""
    return f"- {rule.text}{why}{who} ({limits})"


def fitted(rules, budget):
    shown, size = [], 0
    for rule in rules:
        text = line(rule)
        if size + len(text) + 1 > budget:
            continue
        shown.append(text)
        size += len(text) + 1
    left = len(rules) - len(shown)
    if left:
        shown.append(f"- {left} more in .claude/rules/precedent and .claude/precedent/moments.")
    return "\n".join(shown)


def with_prompt(call, prompt):
    rules = unseen(call)
    if not rules:
        return ""
    tokens = [token for _, token, _ in derive.path_tokens(prompt, call.root)]
    ranked = [(relevance(rule, prompt, tokens), rule) for rule in rules]
    ranked = sorted((item for item in ranked if item[0]), key=lambda item: -item[0])
    chosen = [rule for _, rule in ranked]
    if not chosen:
        return ""
    mark(call, chosen)
    return f"Rules of this project that apply here:\n{fitted(chosen, PROMPT_BUDGET)}"


def after_compaction(call):
    rules = [rule for rule in unseen(call) if rule.until_date and not rule.paths]
    if call.payload.get("source") != "compact" or not rules:
        return ""
    mark(call, rules)
    return f"Rules of this project that apply here:\n{fitted(rules, START_BUDGET)}"


def written(call):
    if call.tool in WRITES:
        return [call.target] if call.target else []
    commands = in_folders(simple_commands(call.command), call.cwd)
    return [
        path
        for command, folder in commands
        for path, _ in written_paths(command, folder, call.root)
    ]


def applies(rule, targets, command):
    if any(paths.matches(pattern, path) for pattern in rule.paths for path in targets):
        return True
    stems = words.stems(rule.moment)
    commits = "commit" in stems and re.search(r"\bgit\b[^|;&]*\bcommit\b", command)
    requests = {"pr", "prs", "pull"} & set(words.tokens(rule.moment))
    return bool(commits or (requests and re.search(r"\bgh pr (?:create|edit)\b", command)))


def before(call):
    rules = unseen(call)
    if not rules:
        return None
    targets = written(call)
    chosen = [rule for rule in rules if applies(rule, targets, call.command)]
    if not chosen:
        return None
    mark(call, chosen)
    what = "run" if call.command else "written"
    return call.deny(
        f"Nothing was {what} yet, because a rule of this project applies here and had not been "
        f"shown:\n{fitted(chosen, DENY_BUDGET - 180)}\nThe next attempt goes through."
    )


def after(call):
    if call.tool in ("Read", *WRITES) and call.target:
        mark(
            call,
            [rule for rule in unseen(call) if applies(rule, [call.target], "")],
        )
