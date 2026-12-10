from collections.abc import Iterable
from dataclasses import dataclass

from .catalog import DUNGEONS, KEYSTONE_LEVELS, SPECIALIZATIONS


@dataclass(frozen=True)
class Completion:
    dungeon_id: str
    specialization_id: str
    keystone_level: int
    timed: bool


def evaluate_victory(
    completions: Iterable[Completion],
    selected_specializations: Iterable[str],
    goal_difficulty: str = "chill",
    victory_requirement: str = "any_spec",
) -> bool:
    """Evaluate only runs from this session that were started with a permit.

    The caller supplies those runs; this evaluator has no timestamps or permit history.
    """
    enabled = set(selected_specializations)
    if not enabled or enabled - SPECIALIZATIONS.keys():
        raise ValueError("Victory evaluation requires known, enabled specializations.")
    if goal_difficulty not in KEYSTONE_LEVELS:
        raise ValueError(f"Unknown goal difficulty: {goal_difficulty!r}.")
    if victory_requirement not in {"any_spec", "all_specs"}:
        raise ValueError(f"Unknown victory requirement: {victory_requirement!r}.")
    minimum = KEYSTONE_LEVELS[goal_difficulty]
    timed_runs = {
        (run.dungeon_id, run.specialization_id)
        for run in completions
        if run.dungeon_id in DUNGEONS
        and run.specialization_id in enabled
        and run.timed
        and run.keystone_level >= minimum
    }
    if victory_requirement == "any_spec":
        return {dungeon for dungeon, _ in timed_runs} == DUNGEONS.keys()
    return all((dungeon, spec) in timed_runs for dungeon in DUNGEONS for spec in enabled)
