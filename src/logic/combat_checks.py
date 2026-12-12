"""Validate live keystone evidence before offering it to the existing check engine."""

from collections import Counter
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path

from .catalog import SPELL_PERMITS, SPELL_PERMIT_SPECS, WOW_IDS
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
    spell_unlocked_at: dict[str, datetime | None]
    spec: str | None = None
    bosses: set[int] = field(default_factory=set)
    reported_bosses: frozenset[int] = frozenset()
    spell_failures: dict[str, str] = field(default_factory=dict)
    deferred_spell_notices: set[str] = field(default_factory=set)

    @property
    def spell_failure(self):
        return next((reason for key, reason in self.spell_failures.items() if self.spec in SPELL_PERMIT_SPECS[key]), None)


class CombatLogChecks:
    def __init__(self):
        self.scope = None
        self.active = {}
        self.permit_times = {}
        self.spec_times = {}
        self.spell_receipts = {}
        self.spell_notices = []
        self.run_invalidated_notice = None
        self.diagnostic = None

    def observe_access(self, scope, dungeons, specs, level, observed_at, *, spell_receipts=None):
        if self.scope != scope:
            self.permit_times.clear()
            self.spec_times.clear()
            if scope is not None:
                self.active = {stream: key for stream, key in self.active.items() if key.scope == scope}
        if scope is not None:
            self.spell_receipts = dict(spell_receipts or {})
        self.scope = scope
        self.level = level
        self.permit_times = {key: self.permit_times.get(key, observed_at) for key in dungeons}
        self.spec_times = {key: self.spec_times.get(key, observed_at) for key in specs}

    def spell_status(self):
        if not self.spell_receipts or self.scope is None:
            return None
        active = max(self.active.values(), key=lambda key: key.start.event_at, default=None)
        states = {}
        for key, received_at in self.spell_receipts.items():
            if active and active.spec is not None and active.spec not in SPELL_PERMIT_SPECS[key]:
                continue
            if received_at is None:
                state = "locked"
            elif active is None:
                state = "unlocked for next key"
            elif key in active.spell_unlocked_at and active.spell_unlocked_at[key] is None:
                state = "pending next key" if active.spell_failure else "pending next boss kill or key completion"
            else:
                state = "unlocked"
            states[key] = state
        if len(states) == 1:
            key, state = next(iter(states.items()))
            return f"{SPELL_PERMITS[key]['name']}: {state}"
        if states:
            return "Spell permits: " + ", ".join(f"{count} {state}" for state, count in Counter(states.values()).items())

    def pending_spell_unlocks(self, scope, receipts):
        if scope is None or scope != self.scope:
            return {}
        active = max(self.active.values(), key=lambda key: key.start.event_at, default=None)
        if active is None:
            return {}
        state = "Next key" if active.spell_failure else "Pending"
        return {
            key: state for key, unlocked_at in active.spell_unlocked_at.items()
            if unlocked_at is None and receipts.get(key) is not None
            and (active.spec is None or active.spec in SPELL_PERMIT_SPECS[key])
        }

    def deferred_notices(self, observed_at):
        active = max(self.active.values(), key=lambda key: key.start.event_at, default=None)
        if active is None or active.scope != self.scope or not active.spell_failure:
            return []
        return self._deferred_notices(active, observed_at)

    def _deferred_notices(self, active, observed_at):
        notices = []
        for key, unlocked_at in active.spell_unlocked_at.items():
            received_at = self.spell_receipts.get(key)
            if (unlocked_at is None and received_at is not None and received_at <= observed_at
                    and active.spec in SPELL_PERMIT_SPECS[key] and key not in active.deferred_spell_notices):
                active.deferred_spell_notices.add(key)
                notices.append(f"{SPELL_PERMITS[key]['name']} permit received: you can use it in your next key. "
                               "This key did not pass spell verification.")
        return notices

    def _observe_cast(self, active, event):
        cast_at = event.event_at if event.timestamp_verified else active.start.event_at
        for key in event.spell_permits:
            if key not in active.spell_unlocked_at or key in active.spell_failures:
                continue
            unlocked_at = active.spell_unlocked_at[key]
            if unlocked_at is not None and cast_at >= unlocked_at:
                continue
            name = SPELL_PERMITS[key]["name"]
            if event.name == "SPELL_CAST_UNVERIFIED":
                reason = f"A possible {name} cast could not be verified"
            else:
                reason = f"{name} used while locked"
            active.spell_failures[key] = reason
            if active.spec in SPELL_PERMIT_SPECS[key]:
                self.diagnostic = f"{reason}. Remaining checks and Goal will not count for this key."

    def consume(self, event) -> tuple[Path, Run] | None:
        self.spell_notices.clear()
        self.run_invalidated_notice = None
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
                unlocked_at = {
                    key: event.event_at if received_at is not None and received_at <= event.event_at else None
                    for key, received_at in self.spell_receipts.items()
                    if specs.intersection(SPELL_PERMIT_SPECS[key])
                }
                self.active[stream] = ActiveKey(event, dungeon, self.scope, specs, unlocked_at)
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

        previous_spec = active.spec
        previous_failure = active.spell_failure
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

        self._observe_cast(active, event)
        failure = active.spell_failure
        if failure:
            if previous_failure is None:
                self.run_invalidated_notice = (
                    f"Run invalidated: {failure}. "
                    "Checks already awarded are kept. Remaining checks and Goal will not count for this key."
                )
            self.spell_notices.extend(self._deferred_notices(active, event.event_at))
        if killed_boss and (
            not event.matched_encounter or event.encounter_id not in WOW_IDS["dungeons"][active.dungeon]["bosses"]
        ):
            self.diagnostic = "Boss kill could not be matched to a supported encounter in this key."
            return None
        result = key_result(event) if event.name == "CHALLENGE_MODE_END" and event.key_level == start.key_level else None
        if failure:
            if self.diagnostic is None and (result or active.spec != previous_spec):
                self.diagnostic = f"{failure}. No further checks or Goal count for this key."
            return None
        if killed_boss or result:
            for key, unlocked_at in active.spell_unlocked_at.items():
                received_at = self.spell_receipts.get(key)
                if unlocked_at is None and received_at is not None and received_at <= event.event_at:
                    active.spell_unlocked_at[key] = event.event_at
                    if active.spec in SPELL_PERMIT_SPECS[key]:
                        when = "you can now use it in this key" if killed_boss else "you can use it in your next key"
                        self.spell_notices.append(f"{SPELL_PERMITS[key]['name']} unlocked: {when}.")
        if killed_boss:
            active.bosses.add(event.encounter_id)
            if active.spec is None and self.diagnostic is None:
                self.diagnostic = "Boss kill seen, but the local specialization at key start could not be verified."

        bosses = frozenset(active.bosses)
        if active.spec is None or (result is None and bosses == active.reported_bosses):
            return None
        active.reported_bosses = bosses
        return active.scope, Run(active.dungeon, active.spec, start.key_level, int(start.event_at.timestamp()),
                                 0, bosses, result or "partial")
