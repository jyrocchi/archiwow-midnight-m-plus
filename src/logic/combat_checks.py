"""Validate live keystone evidence before offering it to the existing check engine."""

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path

from .catalog import WOW_IDS
from .run_import import MAP_IDS, SPEC_IDS, Run


def key_result(event):
    if event.key_result != "Completed (timing unknown)":
        return None
    dungeon = WOW_IDS["dungeons"].get(MAP_IDS.get(event.dungeon_id))
    if dungeon is None or not event.duration_ms or event.build != WOW_IDS["timer_patch"]:
        return "completed"
    return "timed" if event.duration_ms <= dungeon["timer_seconds"] * 1000 else "overtime"


@dataclass
class ActiveKey:
    start: object
    dungeon: str
    scope: Path
    allowed_specs: set[str]
    spec: str | None = None
    bosses: set[int] = field(default_factory=set)
    reported_bosses: frozenset[int] = frozenset()


class CombatLogChecks:
    def __init__(self):
        self.scope = None
        self.active = {}
        self.permit_times = {}
        self.spec_times = {}
        self.diagnostic = None

    def observe_access(self, scope, dungeons, specs, level, observed_at):
        if self.scope != scope:
            self.permit_times.clear()
            self.spec_times.clear()
        self.scope = scope
        self.level = level
        self.permit_times = {key: self.permit_times.get(key, observed_at) for key in dungeons}
        self.spec_times = {key: self.spec_times.get(key, observed_at) for key in specs}

    def consume(self, event) -> tuple[Path, Run] | None:
        self.diagnostic = None
        stream = event.stream
        if event.name == "CHALLENGE_MODE_START":
            self.active.pop(stream, None)
            dungeon = MAP_IDS.get(event.dungeon_id)
            permit_at = self.permit_times.get(dungeon)
            specs = {spec for spec, seen in self.spec_times.items() if seen <= event.event_at}
            if dungeon is None or event.instance_id != WOW_IDS["dungeons"][dungeon]["instance"]:
                self.diagnostic = "Could not identify a Season 2 dungeon at key start."
            elif self.scope is None:
                self.diagnostic = "No eligible Archipelago slot was connected at key start."
            elif event.key_level < self.level:
                self.diagnostic = f"This slot requires a keystone of +{self.level} or higher."
            elif permit_at is None or permit_at > event.event_at:
                self.diagnostic = "The dungeon permit was not observed before key start."
            elif not specs:
                self.diagnostic = "No unlocked specialization was observed before key start."
            else:
                self.active[stream] = ActiveKey(event, dungeon, self.scope, specs)
            return None

        active = self.active.get(stream)
        killed_boss = event.name == "ENCOUNTER_END" and event.difficulty == 8 and event.encounter_result == "Kill"
        if active is None:
            if killed_boss:
                self.diagnostic = "Boss kill seen, but no eligible keystone start was recorded."
            return None
        start = active.start
        if event.name == "COMBAT_LOG_VERSION":
            if (event.dungeon_id, event.instance_id, event.key_level) != (
                start.dungeon_id, start.instance_id, start.key_level,
            ):
                self.active.pop(stream)
            return None
        if event.name == "ZONE_CHANGE" and event.instance_id != start.instance_id:
            self.active.pop(stream)
            return None
        if event.name == "CHALLENGE_MODE_END" and event.instance_id == start.instance_id:
            self.active.pop(stream)
        if event.dungeon_id != start.dungeon_id or event.instance_id != start.instance_id:
            return None

        if event.spec_id is not None and event.spec_at is not None:
            spec = SPEC_IDS.get(event.spec_id)
            if active.spec is None and start.event_at <= event.spec_at <= start.event_at + timedelta(seconds=1):
                if spec not in active.allowed_specs:
                    self.active.pop(stream, None)
                    self.diagnostic = "The local specialization was not enabled and unlocked at key start."
                    return None
                active.spec = spec
            elif active.spec is not None and spec != active.spec:
                self.active.pop(stream, None)
                self.diagnostic = "The local specialization no longer matches the one recorded at key start."
                return None

        if killed_boss:
            if not event.matched_encounter or event.encounter_id not in WOW_IDS["dungeons"][active.dungeon]["bosses"]:
                self.diagnostic = "Boss kill could not be matched to a supported encounter in this key."
                return None
            active.bosses.add(event.encounter_id)
            if active.spec is None:
                self.diagnostic = "Boss kill seen, but the local specialization at key start could not be verified."

        result = key_result(event) if event.name == "CHALLENGE_MODE_END" and event.key_level == start.key_level else None
        bosses = frozenset(active.bosses)
        if active.spec is None or (result is None and bosses == active.reported_bosses):
            return None
        active.reported_bosses = bosses
        return active.scope, Run(active.dungeon, active.spec, start.key_level, int(start.event_at.timestamp()),
                                 0, bosses, result or "partial")
