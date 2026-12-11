import json
import os
import sys
from pathlib import Path


def project_root():
    return os.environ.get("CLAUDE_PROJECT_DIR") or str(Path(__file__).resolve().parents[2])


def deny(reason):
    return {
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": reason,
        }
    }


def block(reason):
    return {"decision": "block", "reason": reason}


def run(decide, answer):
    try:
        reason = decide(json.load(sys.stdin))
    except Exception as error:
        print(f"Guard hook could not read this call, so it is refused: {error!r}", file=sys.stderr)
        sys.exit(2)
    if reason:
        print(json.dumps(answer(reason)))
