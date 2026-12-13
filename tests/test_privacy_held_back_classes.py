import pathlib

import pytest
from test_privacy_access import held, says, values

HELD_BACK = (
    pathlib.Path(__file__).with_name("held_back_wordings_round7.txt").read_text().splitlines()
)


@pytest.mark.parametrize("wording", HELD_BACK)
def test_held_back_class_wording_is_never_kept_by_remember(plugin, wording):
    seed, found = values(12)
    for value in found:
        told = plugin.remember(wording.format(value))
        told += plugin.remember(f"Use the demo box for client calls | why: {wording.format(value)}")
        assert not says(told, value, wording), (seed, value)
        assert not held(plugin, value, wording), (seed, value)


@pytest.mark.parametrize("wording", HELD_BACK)
def test_held_back_class_wording_is_never_kept_by_capture(plugin, wording):
    seed, found = values(12)
    for value in found:
        told = plugin.prompt(f"From now on: {wording.format(value)}") + plugin.stop()
        assert not says(told, value, wording), (seed, value)
        assert not held(plugin, value, wording), (seed, value)
