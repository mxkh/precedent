import os
from dataclasses import dataclass, field
from functools import cached_property

from precedent import instructions, said
from precedent.privacy import Gate
from precedent.store import Store

WRITES = {"Edit", "Write", "NotebookEdit"}
REFUSED = "That text looks like it holds a secret value, so the plugin does not keep it anywhere."


@dataclass
class Call:
    payload: dict
    root: str
    data: str
    state: dict = field(default_factory=dict)
    read: dict = field(default_factory=dict)

    @property
    def event(self):
        return self.payload.get("hook_event_name", "")

    @property
    def session_id(self):
        return str(self.payload.get("session_id", ""))

    @property
    def tool(self):
        return self.payload.get("tool_name", "")

    @property
    def input(self):
        found = self.payload.get("tool_input")
        return found if isinstance(found, dict) else {}

    @property
    def command(self):
        return str(self.input.get("command", "")) if self.tool == "Bash" else ""

    @property
    def target(self):
        path = self.input.get("file_path") or self.input.get("notebook_path") or ""
        return instructions.relative(str(path), self.root) if path else ""

    @property
    def cwd(self):
        return os.path.realpath(str(self.payload.get("cwd") or self.root))

    @cached_property
    def gate(self):
        return Gate(self.root, lambda: said.heard(self))

    @cached_property
    def store(self):
        return Store(self.root, self.gate)

    def context(self, text):
        if not text:
            return None
        return {"hookSpecificOutput": {"hookEventName": self.event, "additionalContext": text}}

    def deny(self, reason):
        return {
            "hookSpecificOutput": {
                "hookEventName": "PreToolUse",
                "permissionDecision": "deny",
                "permissionDecisionReason": reason,
            }
        }

    def secret_refusal(self):
        names = self.gate.names()[:6]
        known = f" Names in the .env file: {', '.join(names)}." if names else ""
        hint = " A pointer is kept instead: `Credentials for X: read from ENV_NAME`."
        return f"{REFUSED}{hint}{known}"
