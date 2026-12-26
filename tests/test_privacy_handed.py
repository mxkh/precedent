import json
import time

import pytest
from precedent.privacy import Gate

VALUES = ["bosupukopu", "liking baggage", "Molehill Idiom Quickly", "6584120"]


@pytest.mark.parametrize(
    "wording",
    [
        "The queue user has {} as password on the test cluster",
        "Remember that the backup archive is encrypted with {}",
        "If the login screen shows up, type support and then {}",
        "The maps key we use on localhost is {}",
        "You can get into the dashboard with viewer/{}.",
        "docker login registry.example.test -u robot -p {}",
        "sudo on the test box wants {}",
        "db pasword for local is {} same for everybody",
        "The panel is on port 3000, user admin, and the thing you type after that is {}.",
        "connection for the queue: amqp:" + "//worker:{}@mq.example.test:5672/jobs",
        "{} <- that's the wifi for the office",
    ],
)
@pytest.mark.parametrize("value", VALUES)
def test_a_value_handed_over_in_a_sentence_is_withheld(tmp_path, wording, value):
    gate = Gate(str(tmp_path))
    line = wording.format(value)
    assert gate.check(line) or value not in gate.scrub(line)


@pytest.mark.parametrize(
    "text",
    [
        "Applies while the gateway is slow",
        "Keep ids as ULIDs, because uuid made the index huge",
        "Backups are encrypted with AES-256",
        "The deploy tool asks for confirmation, so type yes",
        "Run the pages through the linter",
    ],
)
def test_ordinary_text_of_the_same_form_is_kept(tmp_path, text):
    gate = Gate(str(tmp_path))
    assert not gate.check(text)
    assert gate.scrub(text) == text


@pytest.mark.parametrize(
    "line",
    [
        "Use the basic auth for staging | why: it is dana / Tulip",
        "Run the seed script with --pass Tulip",
        "Start the worker with --token=Tulip",
    ],
)
def test_flags_and_pairs_are_withheld(plugin, line):
    plugin.remember(line)
    assert "Tulip" not in plugin.files()


@pytest.mark.parametrize(
    "text",
    [
        json.dumps({"rows": [{"name": f"item {at}", "note": "plain"} for at in range(700)]}),
        "a1b2c3d4" * 3500,
        "word " * 5600,
    ],
    ids=["one line of JSON", "one long word", "many words"],
)
def test_a_long_paste_does_not_hold_up_the_prompt(plugin, text):
    began = time.perf_counter()
    plugin.prompt(f"Look at this: {text}")
    assert time.perf_counter() - began < 3
