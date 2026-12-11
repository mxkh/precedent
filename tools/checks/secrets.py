import re
import sys
from pathlib import Path

from tools.checks.files import report, tracked

NAMES = re.compile(r"grep -E '([^']+)' \| grep -vE '([^']+)'")
SHAPES = re.compile(r"grep -IlE \\\n\s*'([^']+)'")


def patterns(root):
    text = Path(root, "check").read_text()
    names, shapes = NAMES.search(text), SHAPES.search(text)
    if not names or not shapes:
        raise RuntimeError("the secret patterns were not found in ./check")
    found = (*names.groups(), shapes.group(1))
    return [re.compile(item.replace("[:space:]", r"\s")) for item in found]


def problems(root):
    bad_name, good_name, shape = patterns(root)
    found = []
    for name, text in tracked(root):
        if bad_name.search(name) and not good_name.search(name):
            found.append(name)
        lines = text.split("\n")
        found.extend(f"{name}:{n}" for n, line in enumerate(lines, 1) if shape.search(line))
    return found


if __name__ == "__main__":
    sys.exit(report("secret", problems(".")))
