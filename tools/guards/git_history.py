import os
import re

from solution.precedent.shell import simple_commands
from tools.guards.git import git_call, options
from tools.guards.hook import deny, run

MESSAGE_COMMANDS = {"am", "cherry-pick", "commit", "commit-tree", "merge", "notes", "revert", "tag"}
MESSAGE_OPTIONS = ("--message", "--file", "--author", "--date", "--trailer", "--reuse-message")
AI_TRAILER = re.compile(
    r"co-authored-by\s*[:=][^\n]*(?:\b(?:claude|anthropic|openai|chatgpt|gpt|codex|copilot|cursor"
    r"|gemini|aider|devin|grok|mistral|llama|windsurf|ai|assistant)\b|\[bot\])",
    re.IGNORECASE,
)

HISTORY = (
    "Rule: git history is append-only, so `{}` is denied. "
    "Why: the hackathon scores the history as it happened, and its rules forbid squashing, "
    "rebasing and force-pushing. Instead: add a new commit, or use `git revert`."
)
TRAILER = (
    "Rule: commit messages carry no AI co-author trailer. "
    "Why: the owner of this repo decided that commits name only the person who makes them. "
    "Instead: remove the Co-Authored-By line and commit again."
)


def is_long(args, name, shortest):
    return any(len(arg) >= shortest and name.startswith(arg) for arg in args)


def pull_rebases(short, long, config):
    flagged = any(
        arg == "--rebase" or (arg.startswith("--rebase=") and arg != "--rebase=false")
        for arg in long
    )
    configured = any(
        item.lower().startswith("pull.rebase=") and not item.lower().endswith("=false")
        for item in config
    )
    unset = "--no-rebase" in long or "--rebase=false" in long
    return "r" in short or flagged or (configured and not unset)


def rewrite(call):
    name = call.subcommand
    if name in ("rebase", "filter-branch", "filter-repo"):
        return f"git {name}"
    if name == "pull":
        short, long, _, _ = options(call.args, "sX")
        return "git pull --rebase" if pull_rebases(short, long, call.config) else ""
    if name == "commit":
        _, long, _, _ = options(call.args, "mFCct", MESSAGE_OPTIONS)
        return "git commit --amend" if is_long(long, "--amend", 4) else ""
    if name == "reset":
        _, long, _, _ = options(call.args, "")
        return "git reset --hard" if is_long(long, "--hard", 4) else ""
    if name == "push":
        short, long, positional, _ = options(call.args, "o", ("--push-option", "--repo"))
        forced = "f" in short or any(arg.startswith("--force") for arg in long)
        forced = forced or is_long(long, "--mirror", 3)
        forced = forced or any(arg.startswith("+") for arg in positional)
        return "git push --force" if forced else ""
    if name == "update-ref":
        short, _, _, _ = options(call.args, "m")
        return "git update-ref -d" if "d" in short else ""
    return ""


def message_files(call, cwd):
    _, _, _, values = options(call.args, "mFCct", MESSAGE_OPTIONS)
    for name in values.get("-F", []) + values.get("--file", []):
        path = os.path.join(cwd, call.folder, name)
        if os.path.isfile(path):
            with open(path, encoding="utf-8", errors="replace") as file:
                yield file.read()


def reason(command, cwd):
    writes_message = False
    for simple in simple_commands(command):
        call = git_call(simple)
        if call is None:
            continue
        rewritten = rewrite(call)
        if rewritten:
            return HISTORY.format(rewritten)
        if call.subcommand in MESSAGE_COMMANDS:
            writes_message = True
            if any(AI_TRAILER.search(text) for text in message_files(call, cwd)):
                return TRAILER
    return TRAILER if writes_message and AI_TRAILER.search(command) else ""


def decide(payload):
    return reason(payload["tool_input"].get("command", ""), payload.get("cwd", "."))


if __name__ == "__main__":
    run(decide, deny)
