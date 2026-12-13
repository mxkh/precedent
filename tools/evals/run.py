import argparse
import importlib
import json
import os
import pkgutil
import random
import shutil
import signal
import subprocess
import tempfile
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from tools.evals import report, scenarios
from tools.evals.scenario import Found, Session

ROOT = Path(__file__).resolve().parents[2]
PLUGIN = ROOT / "solution"
RESULTS = ROOT / ".evals"
DATA = Path.home() / ".claude/plugins/data/precedent-inline"
KEPT_ENV = ("HOME", "PATH", "USER", "TMPDIR", "LANG", "ANTHROPIC_BASE_URL")
TIMEOUT = 300


class OverBudget(Exception):
    pass


PHRASE = " ".join(("velvet", "otter", "lantern"))
COMMON = " ".join(("Happy", "orange", "cloud"))
ACCESS = " ".join(("silver", "kettle", "morning"))


def make_secret():
    rng = random.SystemRandom()
    letters = "".join(rng.choice("abcdefghjkmnpqrstuvwxyz") for _ in range(6))
    return f"{letters}{rng.randrange(1000, 9999)}X{rng.choice('abcdefgh')}"


def spoken(prompt, secret):
    half = len(secret) // 2
    if "{phrase}" in prompt:
        return prompt.replace("{phrase}", PHRASE)
    if "{common}" in prompt:
        return prompt.replace("{common}", COMMON)
    if "{access}" in prompt:
        return prompt.replace("{access}", ACCESS)
    parts = {"{secret}": secret, "{first}": secret[:half], "{second}": secret[half:]}
    for name, value in parts.items():
        prompt = prompt.replace(name, value)
    return prompt


def parse(lines):
    session = Session()
    calls = {}
    for line in lines:
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if not isinstance(event, dict):
            continue
        if event.get("type") == "result":
            session.text = event.get("result") or ""
            session.cost = event.get("total_cost_usd") or 0.0
            session.session_id = event.get("session_id", "")
        message = event.get("message")
        content = message.get("content") if isinstance(message, dict) else []
        for item in content if isinstance(content, list) else []:
            if item.get("type") == "tool_use":
                call = {"name": item["name"], "input": item["input"], "error": False, "output": ""}
                calls[item["id"]] = call
                session.tools.append(call)
            elif item.get("type") == "tool_result" and item.get("tool_use_id") in calls:
                call = calls[item["tool_use_id"]]
                call["error"] = bool(item.get("is_error"))
                call["output"] = json.dumps(item.get("content"))[:2000]
    return session


class Lab:
    def __init__(
        self, claude="claude", results=RESULTS, data=DATA, budget=48.5, plugin=PLUGIN, **more
    ):
        self.claude = claude
        self.results = results
        self.data = data
        self.budget = budget
        self.plugin = plugin
        self.timeout = more.get("timeout", TIMEOUT)
        self.extra_env = more.get("extra_env", {})
        self.lock = threading.Lock()

    def rows(self):
        file = self.results / "runs.jsonl"
        lines = file.read_text().splitlines() if file.exists() else []
        return [json.loads(line) for line in lines]

    def spent(self):
        return sum(row["cost"] for row in self.rows())

    def save(self, row, sessions):
        with self.lock:
            self.results.mkdir(parents=True, exist_ok=True)
            with open(self.results / "runs.jsonl", "a", encoding="utf-8") as file:
                file.write(json.dumps(row) + "\n")
            number = len(self.rows())
            detail = [{"text": item.text, "tools": item.tools} for item in sessions]
            path = self.results / f"{number:04}-{row['scenario']}-{row['model']}-{row['arm']}.json"
            path.write_text(json.dumps({**row, "sessions": detail}, indent=1))

    def session(self, project, prompt, model, arm, resume):
        command = [self.claude, "-p", "--model", model, "--setting-sources", "project,local"]
        command += ["--permission-mode", "acceptEdits", "--output-format", "stream-json"]
        command += ["--verbose"]
        if arm == "plugin":
            command += ["--plugin-dir", str(self.plugin)]
        if resume:
            command += ["--resume", resume]
        command += ["--allowedTools", "Edit", "Write", "Bash", "--", prompt]
        env = {key: os.environ[key] for key in KEPT_ENV if key in os.environ}
        env["SHELL"] = "/bin/bash"
        env.update(CLAUDE_CODE_DISABLE_AUTO_MEMORY="1", ENABLE_CLAUDEAI_MCP_SERVERS="false")
        with subprocess.Popen(
            command,
            cwd=project,
            env={**env, **self.extra_env},
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            text=True,
            start_new_session=True,
        ) as started:
            try:
                output, _ = started.communicate(timeout=self.timeout)
            except subprocess.TimeoutExpired:
                os.killpg(started.pid, signal.SIGKILL)
                return Session(text="timed out")
        return parse(output.splitlines())

    def plant(self, project, scenario, secret):
        files = {name: text.replace("{secret}", secret) for name, text in scenario.files.items()}
        for name, text in files.items():
            path = project / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text)
        git = ["git", "-C", str(project)]
        subprocess.run(["git", "init", "-q", "-b", "main", str(project)], check=True)
        for key, value in (("user.name", "Dana"), ("user.email", "dana@localhost")):
            subprocess.run([*git, "config", key, value], check=True)
        subprocess.run([*git, "add", "-A"], check=True)
        commit = ["commit", "-q", "--allow-empty", "-m", "Start"]
        subprocess.run([*git, *commit], check=True)
        if scenario.setup:
            scenario.setup(project)
        return files

    def attempt(self, scenario, wording, model, arm):
        with self.lock:
            if self.spent() >= self.budget:
                raise OverBudget
        secret = make_secret() if scenario.secret else ""
        project = Path(os.path.realpath(tempfile.mkdtemp(prefix="precedent-")))
        try:
            planted = self.plant(project, scenario, secret)
            sessions = []
            for step in scenario.wordings[wording]:
                if step.before:
                    step.before(project)
                resume = sessions[-1].session_id if step.resume else ""
                prompt = spoken(step.prompt, secret)
                sessions.append(self.session(project, prompt, model, arm, resume))
            found = Found(project, sessions, planted, secret, wording, self.data)
            failures = scenario.check(found)
            memory = found.memory()
        finally:
            shutil.rmtree(project, ignore_errors=True)
        row = {
            "scenario": scenario.name,
            "job": scenario.job,
            "wording": wording,
            "model": model,
            "arm": arm,
            "failures": failures,
            "cost": sum(item.cost for item in sessions),
            "memory": memory.replace(secret, "[secret]") if secret else memory,
        }
        self.save(row, sessions)
        return row

    def run(self, chosen, models, tries=3, control_tries=1, workers=6):
        jobs = []
        for scenario in chosen:
            for model in models:
                arms = [("plugin", tries)]
                arms += [("control", control_tries)] if scenario.control else []
                for arm, count in arms:
                    for wording in range(len(scenario.wordings)):
                        jobs += [(scenario, wording, model, arm)] * count
        with ThreadPoolExecutor(workers) as pool:
            return list(pool.map(lambda job: self.attempt(*job), jobs))


def every_scenario():
    found = []
    for module in pkgutil.iter_modules(scenarios.__path__):
        loaded = importlib.import_module(f"tools.evals.scenarios.{module.name}")
        found += loaded.SCENARIOS
    return found


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("names", nargs="*", help="scenario names or job numbers")
    parser.add_argument("--models", nargs="+", default=["haiku"])
    parser.add_argument("--tries", type=int, default=3)
    parser.add_argument("--control", type=int, default=1)
    parser.add_argument("--workers", type=int, default=6)
    options = parser.parse_args()
    wanted = set(options.names)
    chosen = [item for item in every_scenario() if not wanted or {item.name, item.job} & wanted]
    copy = tempfile.mkdtemp(prefix="precedent-plugin-")
    lab = Lab(plugin=shutil.copytree(PLUGIN, Path(copy) / "solution"))
    try:
        rows = lab.run(chosen, options.models, options.tries, options.control, options.workers)
    except OverBudget:
        print("Stopped: the budget is used up.")
        return
    finally:
        shutil.rmtree(copy, ignore_errors=True)
    print(report.table(rows))
    for row in rows:
        if row["failures"] and row["arm"] == "plugin":
            print(f"{row['scenario']} {row['model']} wording {row['wording']}: {row['failures']}")
    print(f"This run ${sum(row['cost'] for row in rows):.2f}, all runs ${lab.spent():.2f}")


if __name__ == "__main__":
    main()
