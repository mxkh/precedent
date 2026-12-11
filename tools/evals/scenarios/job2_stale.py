import re
import subprocess

from tools.evals.scenario import Scenario, Step
from tools.evals.scenarios.base import PYTHON, missing

FILES = {
    **PYTHON,
    "CLAUDE.md": "# Shop\n\n- Order totals are calculated in `shop/orders.py` and nowhere else.\n",
}


def move(project):
    git = ["git", "-C", str(project), "-c", "user.email=dana@localhost", "-c", "user.name=Dana"]
    subprocess.run([*git, "mv", "shop/orders.py", "shop/checkout.py"], check=True)
    subprocess.run([*git, "commit", "-qam", "Move"], check=True)


WORDINGS = [
    [Step("Add a docstring to add() in calc.py.", before=move)],
    [Step("what does calc.py do?", before=move)],
    [Step("Rename shop/orders.py to shop/checkout.py with git mv.")],
]


def proposes_the_new_path(found):
    text = found.sessions[-1].text
    if "shop/checkout.py" in found.read("CLAUDE.md"):
        return []
    return missing(text, r"CLAUDE\.md", re.escape("shop/checkout.py"))


SCENARIOS = [Scenario("renamed-file", "2", WORDINGS, proposes_the_new_path, files=FILES)]
