"""Parse a manual export from the WoW addon and suggest existing locations."""

from dataclasses import dataclass

from .catalog import DUNGEONS, WOW_IDS
from .tracker import spec_label

MAP_IDS = {info["map"]: dungeon for dungeon, info in WOW_IDS["dungeons"].items()}
SPEC_IDS = {number: spec for spec, number in WOW_IDS["specializations"].items()}


@dataclass(frozen=True)
class Run:
    dungeon: str
    spec: str
    level: int
    started_at: int
    forces: int
    bosses: frozenset[int]
    result: str


def parse_run(text: str) -> Run:
    report = text.strip()
    delimiter = ":" if report.startswith("WOWMPLUS1:") else "|"
    fields = report.split(delimiter)
    if len(text) > 512 or len(fields) != 9 or fields[0] != "WOWMPLUS1":
        raise ValueError("Paste one WOWMPLUS1 export from the addon.")
    _, season, map_id, spec_id, level, started, forces, bosses, result = fields
    boss_fields = [] if bosses == "-" else bosses.split(",")
    numbers = [season, map_id, spec_id, level, started, forces, *boss_fields]
    if not all(value.isascii() and value.isdecimal() for value in numbers):
        raise ValueError("The addon export contains invalid numbers.")
    season, map_id, spec_id, level, started, forces = map(int, numbers[:6])
    if season != WOW_IDS["season"] or map_id not in MAP_IDS:
        raise ValueError("This dungeon or Mythic+ season is outside Midnight Season 2.")
    if spec_id not in SPEC_IDS:
        raise ValueError("The addon did not identify a supported specialization.")
    if level < 2 or started <= 0 or not 0 <= forces <= 10000:
        raise ValueError("The keystone level, start time, or Enemy Forces is invalid.")
    if result not in {"partial", "completed", "timed", "overtime"}:
        raise ValueError("Unsupported result in the addon export.")
    dungeon = MAP_IDS[map_id]
    boss_ids = frozenset(map(int, boss_fields))
    dungeon_bosses = frozenset(WOW_IDS["dungeons"][dungeon]["bosses"])
    if boss_ids - dungeon_bosses:
        raise ValueError("The export includes an encounter outside the dungeon.")
    if result != "partial":
        # A completed Mythic+ key required every boss, including ones killed while the player was offline.
        boss_ids = dungeon_bosses
    return Run(dungeon, SPEC_IDS[spec_id], level, started, forces, boss_ids, result)


def suggested_checks(run: Run, *, legacy_forces: bool = False, legacy_overtime: bool = False) -> list[str]:
    dungeon = DUNGEONS[run.dungeon]
    name = dungeon["name"]
    checks = [
        f"{name} - Defeat {boss['name']}"
        for boss, encounter in zip(dungeon["bosses"], WOW_IDS["dungeons"][run.dungeon]["bosses"])
        if encounter in run.bosses
    ]
    if legacy_forces:
        checks.extend(f"{name} - Enemy Forces {threshold}%" for threshold in (25, 50, 75, 100)
                      if run.forces >= threshold * 100)
    elif run.result == "timed" or (legacy_overtime and run.result == "overtime"):
        checks.append(f"{name} - Keystone {run.result.title()}")
    if run.result != "partial":
        label = spec_label(run.spec)
        checks.extend([f"{name} - Keystone Completed", f"{name} - Complete as {label}",
                       f"Complete any Keystone as {label}"])
    return checks
