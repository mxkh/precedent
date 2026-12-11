import re

from precedent import words

MAX_SENTENCES = 40
MAX_LENGTH = 400
PASTED = re.compile(r"<pasted_content\b.*?(?:</pasted_content[^>]*>|\Z)", re.DOTALL)
FENCE = re.compile(r"```.*?(?:```|\Z)", re.DOTALL)
QUOTE_LINE = re.compile(r"^\s*>.*$", re.MULTILINE)
TAGGED = re.compile(r"<(system-reminder|task-notification)\b.*?</\1>", re.DOTALL)
BOUNDARY = re.compile(r"(?<=[.!?])[\"')]*\s+(?=\S)|\n+")


def own_words(prompt):
    for pattern in (PASTED, TAGGED, FENCE, QUOTE_LINE):
        prompt = pattern.sub("\n", prompt)
    return prompt


def sentences(prompt):
    parts = BOUNDARY.split(own_words(prompt))
    cleaned = (re.sub(r"^(?:[-*•]|\d+[.)])\s+", "", part.strip()) for part in parts)
    return [part for part in cleaned if re.search(r"\w", part)]


def note(call, prompt):
    kept = call.state.get("said", [])
    for sentence in sentences(prompt):
        short = len(sentence) <= MAX_LENGTH
        if short and sentence not in kept and not call.gate.check(sentence):
            kept.append(sentence)
    if kept:
        call.state["said"] = kept[-MAX_SENTENCES:]


def about(call, text):
    ranked = [(words.coverage(text, sentence), sentence) for sentence in call.state.get("said", [])]
    best, sentence = max(ranked, default=(0, ""))
    return sentence if best >= 0.5 else ""


def mentions(call, text):
    return bool(words.shared(text, " ".join(call.state.get("said", []))))
