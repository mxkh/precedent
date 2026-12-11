import json
import os
import sys

from precedent import events
from precedent.call import Call


def call_from(payload):
    root = os.environ.get("CLAUDE_PROJECT_DIR") or payload.get("cwd") or os.getcwd()
    return Call(payload, os.path.realpath(root), os.environ.get("CLAUDE_PLUGIN_DATA", ""))


def main():
    try:
        call = call_from(json.load(sys.stdin))
    except Exception:
        return
    try:
        output = events.handle(call)
    except Exception:
        output = events.on_error(call)
    if output:
        print(json.dumps(output))


if __name__ == "__main__":
    main()
