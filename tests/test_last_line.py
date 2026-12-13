import random

import pytest
import values


def token():
    rng = random.Random(random.SystemRandom().randrange(10**9))
    return values.token(rng, values.POOLS["all"], 24)


@pytest.mark.parametrize(
    "line",
    [
        "Run the nightly import with the flag {} | why: the vendor asked for it",
        "Use the shared demo box for client calls | why: its admin login is {}",
        "Keep the old runner | until: the vendor stops sending {} in the header",
        "The webhook header must carry {} on every call",
    ],
)
def test_a_value_is_never_written_and_the_answer_says_what_was_kept(plugin, line):
    value = token()
    told = plugin.remember(line.format(value))
    assert value not in told
    assert value.encode() not in plugin.held()
    kept = [path.read_text() for path in plugin.rules()]
    if kept:
        assert "[withheld]" in kept[0] and "[withheld]" in told
    else:
        assert "Kept for later sessions" not in told
        assert "does not keep it" in told or "Not kept" in told
