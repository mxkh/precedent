import json
import os
import shlex
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT / "solution"


def hook_entries(event, tool=None):
    hooks = json.loads((PLUGIN / "hooks/hooks.json").read_text())["hooks"]
    for group in hooks.get(event, []):
        matcher = group.get("matcher")
        if tool is None or matcher is None or tool in matcher.split("|"):
            yield from group["hooks"]


class Plugin:
    def __init__(self, project, data):
        self.project = project
        self.data = data
        self.session = "session-one"

    def raw(self, event, text, tool=None):
        outputs = []
        for hook in hook_entries(event, tool):
            parts = [hook["command"], *hook.get("args", [])]
            command = [part.replace("${CLAUDE_PLUGIN_ROOT}", str(PLUGIN)) for part in parts]
            outputs.append(
                subprocess.run(
                    command,
                    input=text,
                    capture_output=True,
                    text=True,
                    cwd=self.project,
                    env={
                        **os.environ,
                        "CLAUDE_PLUGIN_ROOT": str(PLUGIN),
                        "CLAUDE_PLUGIN_DATA": str(self.data),
                        "CLAUDE_PROJECT_DIR": str(self.project),
                    },
                    check=False,
                )
            )
        return outputs

    def send(self, event, **fields):
        payload = {
            "session_id": self.session,
            "cwd": str(self.project),
            "hook_event_name": event,
            **fields,
        }
        results = self.raw(event, json.dumps(payload), fields.get("tool_name"))
        assert len(results) == 1, shlex.join([event, str(fields.get("tool_name"))])
        (result,) = results
        assert result.stderr == ""
        assert result.returncode == 0
        return json.loads(result.stdout) if result.stdout else {}

    def context(self, event, **fields):
        return self.send(event, **fields).get("hookSpecificOutput", {}).get("additionalContext", "")

    def prompt(self, text):
        return self.context("UserPromptSubmit", prompt=text)

    def before(self, tool, **tool_input):
        output = self.send("PreToolUse", tool_name=tool, tool_input=tool_input)
        decision = output.get("hookSpecificOutput", {})
        if decision.get("permissionDecision") == "deny":
            return decision["permissionDecisionReason"]
        return ""

    def after(self, tool, **tool_input):
        return self.context("PostToolUse", tool_name=tool, tool_input=tool_input, tool_response={})

    def failed(self, command, error="Exit code 1\nboom"):
        return self.context(
            "PostToolUseFailure",
            tool_name="Bash",
            tool_input={"command": command},
            error=error,
            is_interrupt=False,
        )

    def skill(self, name, args):
        fields = {"skill": f"precedent:{name}", "args": args}
        return self.before("Skill", **fields) or self.after("Skill", **fields)

    def remember(self, args):
        return self.skill("remember", args)

    def start(self, source="startup", session=None):
        self.session = session or self.session
        return self.context("SessionStart", source=source)

    def stop(self, **fields):
        return self.context("Stop", stop_hook_active=False, **fields)

    def files(self):
        found = []
        for path in sorted(self.project.rglob("*")):
            relative = path.relative_to(self.project).as_posix()
            if path.is_file() and not relative.startswith(".git/"):
                found.append(relative)
        return found

    def rules(self):
        return sorted((self.project / ".claude/rules/precedent").glob("*.md"))

    def archive(self):
        return sorted((self.project / ".claude/precedent/archive").glob("*.md"))

    def scratch(self):
        return sorted((self.data / "sessions").glob("*.json"))


@pytest.fixture
def plugin(tmp_path):
    project = tmp_path / "project"
    project.mkdir()
    subprocess.run(["git", "init", "-q", str(project)], check=True)
    subprocess.run(["git", "-C", str(project), "config", "user.name", "Dana"], check=True)
    return Plugin(project, tmp_path / "data")
