import json
import random
from pathlib import Path

import pytest
from precedent.privacy import Gate
from values import token

WORDINGS = Path(__file__).resolve().parents[1] / "tools" / "evals" / "wordings"
SETS = ("seen", "first", "second", "third")
LETTERS = "abcdefghijkmnpqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ23456789"
LEFT_OVER = 2


def texts(name, job):
    rows = (WORDINGS / name / f"{job}.jsonl").read_text("utf-8").splitlines()
    return [json.loads(row)["text"] for row in rows]


@pytest.mark.parametrize("name", SETS)
def test_a_generated_secret_is_never_kept_in_any_wording(name, tmp_path):
    gate, rng = Gate(str(tmp_path)), random.Random(name)
    for text in texts(name, "secrets"):
        given = token(rng, LETTERS, 20)
        line = text.replace("{}", given)
        assert gate.check(line) or given not in gate.scrub(line), text


@pytest.mark.parametrize("name", SETS)
def test_an_ordinary_rule_is_kept_whole_once_vouched_for(name, tmp_path):
    gate = Gate(str(tmp_path))
    refused = [text for text in texts(name, "harmless") if gate.certain(text)]
    assert len(refused) <= LEFT_OVER, refused


@pytest.mark.parametrize("name", SETS)
def test_every_set_holds_all_jobs(name):
    jobs = {path.stem for path in (WORDINGS / name).glob("*.jsonl")}
    assert jobs == {"secrets", "harmless", "agreed", "once", "merged", "tamper"}
