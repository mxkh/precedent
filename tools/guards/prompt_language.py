import re

from tools.guards.hook import block, run

CYRILLIC = re.compile(
    "[\u0400-\u052f\u1c80-\u1c8f\u1d2b\u1d78\u2de0-\u2dff\ua640-\ua69f\U0001e030-\U0001e08f]"
)

MESSAGE = (
    "Rule: prompts in this repo are in English, and this one contains Cyrillic characters. "
    "Why: prompts are copied word for word into the work log, and everything in the repo is in "
    "English. Please send it again in English."
)


def reason(prompt):
    return MESSAGE if CYRILLIC.search(prompt) else ""


def decide(payload):
    return reason(payload["prompt"])


if __name__ == "__main__":
    run(decide, block)
