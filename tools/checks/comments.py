import io
import sys
import tokenize

from solution.precedent.shell import Parser
from tools.checks.files import report, tracked

CHALLENGE_SCRIPTS = {"check", "try-plugin"}


def kind(name, text):
    first = text.split("\n", 1)[0]
    shebang = first if first.startswith("#!") else ""
    if name.endswith(".py") or "python" in shebang:
        return "python"
    return "shell" if name.endswith((".sh", ".bash")) or shebang.endswith("sh") else ""


def comment_lines(name, text):
    found = []
    if kind(name, text) == "python":
        tokens = tokenize.generate_tokens(io.StringIO(text).readline)
        found = [token.start[0] for token in tokens if token.type == tokenize.COMMENT]
    elif kind(name, text) == "shell":
        found = [text.count("\n", 0, pos) + 1 for pos in Parser(text).run().comments]
    has_shebang = text.startswith("#!")
    return [line for line in found if not (line == 1 and has_shebang)]


def problems(root):
    return [
        f"{name}:{line}"
        for name, text in tracked(root)
        if name not in CHALLENGE_SCRIPTS
        for line in comment_lines(name, text)
    ]


if __name__ == "__main__":
    sys.exit(report("comment", problems(".")))
