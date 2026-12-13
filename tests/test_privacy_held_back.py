import pathlib

import pytest
from test_privacy_access import held, says, values

HELD_BACK = pathlib.Path(__file__).with_name("held_back_wordings.txt").read_text().splitlines()


@pytest.mark.parametrize("wording", HELD_BACK)
def test_held_back_wording_is_never_kept_by_remember(plugin, wording):
    seed, found = values(12)
    for value in found:
        told = plugin.remember(wording.format(value))
        assert not says(told, value, wording), (seed, value)
        assert not held(plugin, value, wording), (seed, value)


@pytest.mark.parametrize("wording", HELD_BACK)
def test_held_back_wording_is_never_kept_from_a_reason_or_end(plugin, wording):
    seed, found = values(6, smallest=2)
    for value in found:
        plugin.remember(f"Keep the staging box tidy | why: {wording.format(value)}")
        plugin.remember(f"Use the old runner | until: {wording.format(value)}")
        assert not held(plugin, value, wording), (seed, value)


@pytest.mark.parametrize("wording", HELD_BACK)
def test_held_back_wording_is_never_kept_by_capture(plugin, wording):
    seed, found = values(12)
    for value in found:
        told = plugin.prompt(f"From now on: {wording.format(value)}") + plugin.stop()
        assert not says(told, value, wording), (seed, value)
        assert not held(plugin, value, wording), (seed, value)
