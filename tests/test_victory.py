from itertools import cycle

import pytest

from logic.catalog import DUNGEONS
from logic.victory import Completion, evaluate_victory

SPECS = ("warlock_affliction", "warlock_demonology", "warlock_destruction")


def completion_set(level, specs=(SPECS[0],)):
    return [Completion(dungeon, spec, level, True) for dungeon, spec in zip(DUNGEONS, cycle(specs))]


@pytest.mark.parametrize("difficulty,level,expected", [
    ("prueba", 2, True), ("prueba", 3, True), ("prueba", 1, False),
    ("chill", 10, True), ("chill", 9, False),
    ("express", 13, True), ("express", 11, False),
    ("normal", 15, True), ("normal", 14, False),
    ("hard", 18, True), ("hard", 17, False),
    ("insano", 20, True), ("insano", 19, False),
])
def test_difficulty(difficulty, level, expected):
    assert evaluate_victory(completion_set(level), SPECS, difficulty) is expected


@pytest.mark.parametrize("difficulty,level", [("chill", 10), ("hard", 18), ("insano", 20)])
def test_incomplete_and_overtime(difficulty, level):
    valid = completion_set(level)
    assert not evaluate_victory(valid[:-1], SPECS, difficulty)
    overtime = Completion(valid[-1].dungeon_id, SPECS[0], level, False)
    assert not evaluate_victory([*valid[:-1], overtime], SPECS, difficulty)


@pytest.mark.parametrize("difficulty,level", [("chill", 10), ("hard", 18), ("insano", 20)])
def test_victory_modes(difficulty, level):
    assert evaluate_victory(completion_set(level, SPECS), SPECS, difficulty)
    assert not evaluate_victory(completion_set(level), SPECS, difficulty, "all_specs")
    complete = [run for spec in SPECS for run in completion_set(level, [spec])]
    assert len(complete) == 24
    assert evaluate_victory(complete, SPECS, difficulty, "all_specs")
    assert not evaluate_victory(complete[:-1] * 2, SPECS, difficulty, "all_specs")


def test_ignore_other_dungeons_and_specializations():
    valid = completion_set(10)
    wrong_spec = Completion(valid[-1].dungeon_id, "mage_fire", 25, True)
    wrong_dungeon = Completion("other_dungeon", SPECS[0], 25, True)
    assert not evaluate_victory([*valid[:-1], wrong_spec, wrong_dungeon], SPECS)
    assert evaluate_victory([*valid, wrong_spec, wrong_dungeon], SPECS)
