import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
WORLD_PACKAGE = "manual_wowmidnight_riceware"
GAME_ID = "Manual_WoWMidnight_Riceware"
AP_VERSION = (0, 6, 8)
VERSION = "0.3.0"


def ensure(condition, message):
    if not condition:
        raise ValueError(message)


def unique(entries, key, label):
    ensure(len({entry[key] for entry in entries}) == len(entries), f"Duplicate {key} in {label}.")


def validate_entries(entries, label, max_index):
    for key in ("id", "index", "name"):
        unique(entries, key, label)
    for entry in entries:
        ensure(re.fullmatch(r"[a-z][a-z0-9_]*", entry["id"]), f"Invalid ID in {label}: {entry['id']}")
        ensure(type(entry["index"]) is int and 1 <= entry["index"] <= max_index, f"Invalid index in {label}.")
        ensure(isinstance(entry["name"], str) and entry["name"].strip(), f"Missing name in {label}.")


def validate_catalogs():
    catalog = SRC / "catalog"
    season = json.loads((catalog / "midnight_s2.json").read_text(encoding="utf-8"))
    classes = json.loads((catalog / "classes.json").read_text(encoding="utf-8"))
    specs = json.loads((catalog / "specializations.json").read_text(encoding="utf-8"))
    dungeons = season["dungeons"]
    ensure((season["expansion"], season["season"]) == ("Midnight", 2), "Incorrect season metadata.")
    ensure(len(dungeons) == 8 and sum(len(d["bosses"]) for d in dungeons) == 28, "Expected 8 dungeons and 28 bosses.")
    validate_entries(dungeons, "dungeons", 89)
    unique(dungeons, "zone_id", "dungeons")
    for dungeon in dungeons:
        ensure(dungeon["origin"] and dungeon["zone_id"] > 0 and dungeon["bosses"], f"Missing metadata: {dungeon['id']}.")
        validate_entries(dungeon["bosses"], dungeon["id"], 19)

    ensure(len(classes) == 13 and len(specs) == 40, "Expected 13 classes and 40 specializations.")
    validate_entries(classes, "classes", 99)
    unique(specs, "id", "specializations")
    unique(specs, "index", "specializations")
    class_ids = {entry["id"] for entry in classes}
    ensure({spec["class_id"] for spec in specs} == class_ids, "Specializations do not cover exactly the known classes.")
    for class_id in class_ids:
        validate_entries([spec for spec in specs if spec["class_id"] == class_id], class_id, 99)
    for spec in specs:
        expected_id = f"{spec['class_id']}_{spec['name'].lower().replace(' ', '_')}"
        ensure(spec["id"] == expected_id, f"Invalid class/spec identifier: {spec['id']}.")
    ensure(Counter(spec["role"] for spec in specs) == {"tank": 6, "healer": 7, "dps": 27}, "Invalid role distribution.")
    return dungeons, classes, specs


def validate_structure():
    required_paths = (
        "__init__.py", "archipelago.json", "container.py", "Data.py", "DataValidation.py", "Game.py", "Helpers.py",
        "Items.py", "Locations.py", "ManualClient.py", "ChecksView.py", "Meta.py", "Options.py", "Regions.py", "Rules.py",
        "hooks/__init__.py", "hooks/Data.py", "hooks/Helpers.py", "hooks/Options.py", "hooks/Rules.py",
        "hooks/World.py", "test/__init__.py", "test/manual_test.py", "docs/setup_en.md",
        "docs/en_Manual_WoWMidnight_Riceware.md",
        "data/game.json", "data/items.json", "data/locations.json", "data/regions.json",
        "data/categories.json", "data/events.json", "data/options.json", "data/meta.json",
        "catalog/__init__.py", "logic/__init__.py", "logic/catalog.py", "logic/permits.py",
        "catalog/wow_ids.json", "logic/run_import.py", "logic/timed_store.py",
        "logic/tracker.py", "logic/validation.py", "logic/victory.py",
    )
    for relative in required_paths:
        ensure((SRC / relative).is_file(), f"APWorld package is missing {relative}.")
    game = json.loads((SRC / "data/game.json").read_text(encoding="utf-8"))
    ensure(f"Manual_{game['game']}_{game['creator']}" == GAME_ID, "Manual game ID does not match.")
    manifest = json.loads((SRC / "archipelago.json").read_text(encoding="utf-8"))
    ensure(manifest["game"] == GAME_ID and manifest["world_version"] == VERSION, "APWorld manifest identity does not match.")
    ensure(manifest["minimum_ap_version"] == ".".join(map(str, AP_VERSION)), "APWorld manifest minimum AP version does not match.")


if __name__ == "__main__":
    validate_catalogs()
    validate_structure()
    print(f"Catalogs and APWorld structure are valid: {GAME_ID}")
